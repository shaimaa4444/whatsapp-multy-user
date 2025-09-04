import asyncio
import logging
import json
import hashlib
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, text
import numpy as np
from sentence_transformers import SentenceTransformer
import faiss
import openai
from pathlib import Path
import pickle
import re
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.document_loaders import (
    PyPDFLoader, TextLoader, CSVLoader, 
    UnstructuredWordDocumentLoader, UnstructuredExcelLoader
)
from langchain.schema import Document

from ..core.config import settings
from ..models.knowledge_base import KnowledgeBase, KnowledgeDocument, DocumentChunk
from ..models.user import User
from ..schemas.ai_services import (
    RAGQueryRequest, RAGQueryResponse, RAGSource,
    KnowledgeBaseCreate, KnowledgeBaseUpdate, KnowledgeBaseResponse,
    DocumentProcessingRequest, DocumentProcessingResponse,
    ProcessingStatus
)

logger = logging.getLogger(__name__)

class RAGService:
    def __init__(self):
        self.openai_client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.embedding_model = None
        self.vector_stores = {}  # Cache for FAISS indices
        self.chunk_size = 1000
        self.chunk_overlap = 200
        self.max_chunks_per_query = 5
        
        # Initialize embedding model
        self._initialize_embedding_model()
        
        # Initialize text splitter
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""]
        )

    def _initialize_embedding_model(self):
        """Initialize the embedding model"""
        try:
            # Use multilingual model for Arabic and English support
            self.embedding_model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
            logger.info("Embedding model initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize embedding model: {e}")
            self.embedding_model = None

    async def create_knowledge_base(
        self, 
        db: Session, 
        user_id: int, 
        kb_data: KnowledgeBaseCreate
    ) -> KnowledgeBaseResponse:
        """Create a new knowledge base"""
        try:
            # Check if knowledge base with same name exists
            existing_kb = db.query(KnowledgeBase).filter(
                and_(
                    KnowledgeBase.user_id == user_id,
                    KnowledgeBase.name == kb_data.name
                )
            ).first()
            
            if existing_kb:
                raise ValueError(f"Knowledge base '{kb_data.name}' already exists")
            
            # Create knowledge base
            kb = KnowledgeBase(
                user_id=user_id,
                name=kb_data.name,
                description=kb_data.description,
                language=kb_data.language or "ar",
                is_public=kb_data.is_public or False,
                settings=kb_data.settings or {}
            )
            
            db.add(kb)
            db.commit()
            db.refresh(kb)
            
            # Initialize vector store for this knowledge base
            await self._initialize_vector_store(kb.id)
            
            return KnowledgeBaseResponse(
                id=kb.id,
                user_id=kb.user_id,
                name=kb.name,
                description=kb.description,
                language=kb.language,
                is_public=kb.is_public,
                document_count=0,
                total_chunks=0,
                total_size=0,
                settings=kb.settings,
                created_at=kb.created_at,
                updated_at=kb.updated_at
            )
            
        except Exception as e:
            logger.error(f"Error creating knowledge base: {e}")
            raise

    async def update_knowledge_base(
        self, 
        db: Session, 
        user_id: int, 
        kb_id: int, 
        kb_data: KnowledgeBaseUpdate
    ) -> KnowledgeBaseResponse:
        """Update knowledge base"""
        try:
            kb = db.query(KnowledgeBase).filter(
                and_(
                    KnowledgeBase.id == kb_id,
                    KnowledgeBase.user_id == user_id
                )
            ).first()
            
            if not kb:
                raise ValueError("Knowledge base not found")
            
            # Update fields
            for field, value in kb_data.dict(exclude_unset=True).items():
                setattr(kb, field, value)
            
            kb.updated_at = datetime.utcnow()
            db.commit()
            db.refresh(kb)
            
            return await self.get_knowledge_base(db, user_id, kb_id)
            
        except Exception as e:
            logger.error(f"Error updating knowledge base: {e}")
            raise

    async def get_knowledge_base(
        self, 
        db: Session, 
        user_id: int, 
        kb_id: int
    ) -> KnowledgeBaseResponse:
        """Get knowledge base details"""
        try:
            kb = db.query(KnowledgeBase).filter(
                and_(
                    KnowledgeBase.id == kb_id,
                    or_(
                        KnowledgeBase.user_id == user_id,
                        KnowledgeBase.is_public == True
                    )
                )
            ).first()
            
            if not kb:
                raise ValueError("Knowledge base not found")
            
            # Get statistics
            document_count = db.query(func.count(KnowledgeDocument.id)).filter(
                KnowledgeDocument.knowledge_base_id == kb_id
            ).scalar()
            
            total_chunks = db.query(func.count(DocumentChunk.id)).filter(
                DocumentChunk.knowledge_base_id == kb_id
            ).scalar()
            
            total_size = db.query(func.sum(KnowledgeDocument.file_size)).filter(
                KnowledgeDocument.knowledge_base_id == kb_id
            ).scalar() or 0
            
            return KnowledgeBaseResponse(
                id=kb.id,
                user_id=kb.user_id,
                name=kb.name,
                description=kb.description,
                language=kb.language,
                is_public=kb.is_public,
                document_count=document_count,
                total_chunks=total_chunks,
                total_size=total_size,
                settings=kb.settings,
                created_at=kb.created_at,
                updated_at=kb.updated_at
            )
            
        except Exception as e:
            logger.error(f"Error getting knowledge base: {e}")
            raise

    async def list_knowledge_bases(
        self, 
        db: Session, 
        user_id: int, 
        include_public: bool = True
    ) -> List[KnowledgeBaseResponse]:
        """List user's knowledge bases"""
        try:
            query = db.query(KnowledgeBase)
            
            if include_public:
                query = query.filter(
                    or_(
                        KnowledgeBase.user_id == user_id,
                        KnowledgeBase.is_public == True
                    )
                )
            else:
                query = query.filter(KnowledgeBase.user_id == user_id)
            
            knowledge_bases = query.order_by(KnowledgeBase.created_at.desc()).all()
            
            results = []
            for kb in knowledge_bases:
                kb_response = await self.get_knowledge_base(db, user_id, kb.id)
                results.append(kb_response)
            
            return results
            
        except Exception as e:
            logger.error(f"Error listing knowledge bases: {e}")
            raise

    async def delete_knowledge_base(
        self, 
        db: Session, 
        user_id: int, 
        kb_id: int
    ) -> bool:
        """Delete knowledge base"""
        try:
            kb = db.query(KnowledgeBase).filter(
                and_(
                    KnowledgeBase.id == kb_id,
                    KnowledgeBase.user_id == user_id
                )
            ).first()
            
            if not kb:
                raise ValueError("Knowledge base not found")
            
            # Delete all related data
            db.query(DocumentChunk).filter(
                DocumentChunk.knowledge_base_id == kb_id
            ).delete()
            
            db.query(KnowledgeDocument).filter(
                KnowledgeDocument.knowledge_base_id == kb_id
            ).delete()
            
            db.delete(kb)
            db.commit()
            
            # Remove vector store
            if kb_id in self.vector_stores:
                del self.vector_stores[kb_id]
            
            return True
            
        except Exception as e:
            logger.error(f"Error deleting knowledge base: {e}")
            raise

    async def process_document(
        self, 
        db: Session, 
        user_id: int, 
        request: DocumentProcessingRequest
    ) -> DocumentProcessingResponse:
        """Process document and add to knowledge base"""
        try:
            # Verify knowledge base access
            kb = db.query(KnowledgeBase).filter(
                and_(
                    KnowledgeBase.id == request.knowledge_base_id,
                    KnowledgeBase.user_id == user_id
                )
            ).first()
            
            if not kb:
                raise ValueError("Knowledge base not found")
            
            # Create document record
            doc = KnowledgeDocument(
                knowledge_base_id=request.knowledge_base_id,
                user_id=user_id,
                filename=request.filename,
                file_type=request.file_type,
                file_size=request.file_size or 0,
                file_path=request.file_path,
                processing_status=ProcessingStatus.PROCESSING,
                metadata=request.metadata or {}
            )
            
            db.add(doc)
            db.commit()
            db.refresh(doc)
            
            try:
                # Process document in background
                await self._process_document_content(db, doc)
                
                # Update status
                doc.processing_status = ProcessingStatus.COMPLETED
                doc.processed_at = datetime.utcnow()
                db.commit()
                
                return DocumentProcessingResponse(
                    document_id=doc.id,
                    knowledge_base_id=doc.knowledge_base_id,
                    filename=doc.filename,
                    status=doc.processing_status,
                    chunks_created=doc.chunk_count or 0,
                    processing_time=0.0,  # Calculate actual time
                    error_message=None,
                    created_at=doc.created_at,
                    processed_at=doc.processed_at
                )
                
            except Exception as e:
                # Update status on error
                doc.processing_status = ProcessingStatus.FAILED
                doc.error_message = str(e)
                db.commit()
                
                return DocumentProcessingResponse(
                    document_id=doc.id,
                    knowledge_base_id=doc.knowledge_base_id,
                    filename=doc.filename,
                    status=doc.processing_status,
                    chunks_created=0,
                    processing_time=0.0,
                    error_message=str(e),
                    created_at=doc.created_at,
                    processed_at=None
                )
                
        except Exception as e:
            logger.error(f"Error processing document: {e}")
            raise

    async def _process_document_content(self, db: Session, doc: KnowledgeDocument):
        """Process document content and create chunks"""
        try:
            # Load document based on file type
            documents = await self._load_document(doc.file_path, doc.file_type)
            
            if not documents:
                raise ValueError("No content extracted from document")
            
            # Split into chunks
            all_chunks = []
            for document in documents:
                chunks = self.text_splitter.split_text(document.page_content)
                for i, chunk_text in enumerate(chunks):
                    all_chunks.append({
                        "text": chunk_text,
                        "metadata": {
                            **document.metadata,
                            "chunk_index": i,
                            "source": doc.filename
                        }
                    })
            
            if not all_chunks:
                raise ValueError("No chunks created from document")
            
            # Generate embeddings
            embeddings = await self._generate_embeddings([chunk["text"] for chunk in all_chunks])
            
            # Save chunks to database
            chunk_records = []
            for i, (chunk_data, embedding) in enumerate(zip(all_chunks, embeddings)):
                chunk_record = DocumentChunk(
                    knowledge_base_id=doc.knowledge_base_id,
                    document_id=doc.id,
                    chunk_index=i,
                    content=chunk_data["text"],
                    embedding=embedding.tolist(),  # Convert numpy array to list
                    metadata=chunk_data["metadata"],
                    content_hash=hashlib.md5(chunk_data["text"].encode()).hexdigest()
                )
                chunk_records.append(chunk_record)
            
            db.add_all(chunk_records)
            
            # Update document chunk count
            doc.chunk_count = len(chunk_records)
            db.commit()
            
            # Update vector store
            await self._update_vector_store(doc.knowledge_base_id, chunk_records)
            
        except Exception as e:
            logger.error(f"Error processing document content: {e}")
            raise

    async def _load_document(self, file_path: str, file_type: str) -> List[Document]:
        """Load document based on file type"""
        try:
            file_path = Path(file_path)
            
            if not file_path.exists():
                raise FileNotFoundError(f"File not found: {file_path}")
            
            if file_type.lower() == "pdf":
                loader = PyPDFLoader(str(file_path))
            elif file_type.lower() == "txt":
                loader = TextLoader(str(file_path), encoding="utf-8")
            elif file_type.lower() == "csv":
                loader = CSVLoader(str(file_path))
            elif file_type.lower() in ["doc", "docx"]:
                loader = UnstructuredWordDocumentLoader(str(file_path))
            elif file_type.lower() in ["xls", "xlsx"]:
                loader = UnstructuredExcelLoader(str(file_path))
            else:
                # Fallback to text loader
                loader = TextLoader(str(file_path), encoding="utf-8")
            
            documents = loader.load()
            return documents
            
        except Exception as e:
            logger.error(f"Error loading document: {e}")
            raise

    async def _generate_embeddings(self, texts: List[str]) -> np.ndarray:
        """Generate embeddings for texts"""
        try:
            if not self.embedding_model:
                raise ValueError("Embedding model not initialized")
            
            # Generate embeddings in batches
            batch_size = 32
            all_embeddings = []
            
            for i in range(0, len(texts), batch_size):
                batch_texts = texts[i:i + batch_size]
                batch_embeddings = self.embedding_model.encode(
                    batch_texts,
                    convert_to_numpy=True,
                    show_progress_bar=False
                )
                all_embeddings.append(batch_embeddings)
            
            return np.vstack(all_embeddings)
            
        except Exception as e:
            logger.error(f"Error generating embeddings: {e}")
            raise

    async def _initialize_vector_store(self, kb_id: int):
        """Initialize FAISS vector store for knowledge base"""
        try:
            # Create empty FAISS index
            dimension = 384  # Dimension for paraphrase-multilingual-MiniLM-L12-v2
            index = faiss.IndexFlatIP(dimension)  # Inner product for cosine similarity
            
            self.vector_stores[kb_id] = {
                "index": index,
                "chunk_ids": [],
                "last_updated": datetime.utcnow()
            }
            
        except Exception as e:
            logger.error(f"Error initializing vector store: {e}")
            raise

    async def _update_vector_store(self, kb_id: int, chunks: List[DocumentChunk]):
        """Update vector store with new chunks"""
        try:
            if kb_id not in self.vector_stores:
                await self._initialize_vector_store(kb_id)
            
            vector_store = self.vector_stores[kb_id]
            
            # Prepare embeddings and IDs
            embeddings = np.array([chunk.embedding for chunk in chunks], dtype=np.float32)
            chunk_ids = [chunk.id for chunk in chunks]
            
            # Normalize embeddings for cosine similarity
            faiss.normalize_L2(embeddings)
            
            # Add to index
            vector_store["index"].add(embeddings)
            vector_store["chunk_ids"].extend(chunk_ids)
            vector_store["last_updated"] = datetime.utcnow()
            
        except Exception as e:
            logger.error(f"Error updating vector store: {e}")
            raise

    async def query_knowledge_base(
        self, 
        db: Session, 
        user_id: int, 
        request: RAGQueryRequest
    ) -> RAGQueryResponse:
        """Query knowledge base using RAG"""
        start_time = datetime.utcnow()
        
        try:
            # Verify knowledge base access
            kb = db.query(KnowledgeBase).filter(
                and_(
                    KnowledgeBase.id == request.knowledge_base_id,
                    or_(
                        KnowledgeBase.user_id == user_id,
                        KnowledgeBase.is_public == True
                    )
                )
            ).first()
            
            if not kb:
                raise ValueError("Knowledge base not found")
            
            # Generate query embedding
            query_embedding = await self._generate_embeddings([request.query])
            query_embedding = query_embedding[0]
            
            # Search similar chunks
            similar_chunks = await self._search_similar_chunks(
                kb.id, query_embedding, request.max_results or self.max_chunks_per_query
            )
            
            if not similar_chunks:
                return RAGQueryResponse(
                    query=request.query,
                    answer="لم أجد معلومات ذات صلة بسؤالك في قاعدة المعرفة.",
                    sources=[],
                    confidence=0.0,
                    processing_time=0.0,
                    created_at=start_time
                )
            
            # Generate answer using retrieved context
            answer = await self._generate_answer(
                request.query, similar_chunks, request.language or "ar"
            )
            
            # Prepare sources
            sources = []
            for chunk_data in similar_chunks:
                chunk, similarity = chunk_data["chunk"], chunk_data["similarity"]
                doc = db.query(KnowledgeDocument).filter(
                    KnowledgeDocument.id == chunk.document_id
                ).first()
                
                sources.append(RAGSource(
                    document_id=chunk.document_id,
                    document_name=doc.filename if doc else "Unknown",
                    chunk_id=chunk.id,
                    content=chunk.content[:500] + "..." if len(chunk.content) > 500 else chunk.content,
                    similarity_score=float(similarity),
                    metadata=chunk.metadata
                ))
            
            # Calculate overall confidence
            confidence = sum(s.similarity_score for s in sources) / len(sources) if sources else 0.0
            
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            return RAGQueryResponse(
                query=request.query,
                answer=answer,
                sources=sources,
                confidence=confidence,
                processing_time=processing_time,
                created_at=start_time
            )
            
        except Exception as e:
            logger.error(f"Error querying knowledge base: {e}")
            raise

    async def _search_similar_chunks(
        self, 
        kb_id: int, 
        query_embedding: np.ndarray, 
        max_results: int
    ) -> List[Dict[str, Any]]:
        """Search for similar chunks in vector store"""
        try:
            if kb_id not in self.vector_stores:
                # Load vector store from database
                await self._load_vector_store(kb_id)
            
            vector_store = self.vector_stores[kb_id]
            index = vector_store["index"]
            chunk_ids = vector_store["chunk_ids"]
            
            if index.ntotal == 0:
                return []
            
            # Normalize query embedding
            query_embedding = query_embedding.reshape(1, -1).astype(np.float32)
            faiss.normalize_L2(query_embedding)
            
            # Search
            similarities, indices = index.search(query_embedding, min(max_results, index.ntotal))
            
            # Get chunks from database
            results = []
            for similarity, idx in zip(similarities[0], indices[0]):
                if idx < len(chunk_ids):
                    chunk_id = chunk_ids[idx]
                    chunk = db.query(DocumentChunk).filter(
                        DocumentChunk.id == chunk_id
                    ).first()
                    
                    if chunk:
                        results.append({
                            "chunk": chunk,
                            "similarity": float(similarity)
                        })
            
            # Filter by minimum similarity threshold
            min_similarity = 0.3
            results = [r for r in results if r["similarity"] >= min_similarity]
            
            return results
            
        except Exception as e:
            logger.error(f"Error searching similar chunks: {e}")
            return []

    async def _load_vector_store(self, kb_id: int):
        """Load vector store from database"""
        try:
            # Get all chunks for this knowledge base
            chunks = db.query(DocumentChunk).filter(
                DocumentChunk.knowledge_base_id == kb_id
            ).all()
            
            if not chunks:
                await self._initialize_vector_store(kb_id)
                return
            
            # Initialize vector store
            await self._initialize_vector_store(kb_id)
            
            # Add chunks to vector store
            await self._update_vector_store(kb_id, chunks)
            
        except Exception as e:
            logger.error(f"Error loading vector store: {e}")
            raise

    async def _generate_answer(
        self, 
        query: str, 
        similar_chunks: List[Dict[str, Any]], 
        language: str = "ar"
    ) -> str:
        """Generate answer using retrieved context"""
        try:
            # Prepare context from similar chunks
            context_parts = []
            for chunk_data in similar_chunks:
                chunk = chunk_data["chunk"]
                context_parts.append(chunk.content)
            
            context = "\n\n".join(context_parts)
            
            # Prepare prompt
            if language == "ar":
                system_prompt = """أنت مساعد ذكي متخصص في الإجابة على الأسئلة باستخدام المعلومات المتوفرة.
قم بالإجابة على السؤال بناءً على السياق المعطى فقط.
إذا لم تجد إجابة في السياق، قل أنك لا تملك معلومات كافية.
كن دقيقاً ومفيداً في إجابتك."""
                
                user_prompt = f"""السياق:
{context}

السؤال: {query}

الإجابة:"""
            else:
                system_prompt = """You are an intelligent assistant specialized in answering questions using available information.
Answer the question based only on the given context.
If you don't find an answer in the context, say you don't have enough information.
Be accurate and helpful in your response."""
                
                user_prompt = f"""Context:
{context}

Question: {query}

Answer:"""
            
            # Generate answer using OpenAI
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
            
            response = await self.openai_client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=messages,
                max_tokens=500,
                temperature=0.3
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"Error generating answer: {e}")
            return "عذراً، حدث خطأ أثناء إنشاء الإجابة."

    def get_processing_status(
        self, 
        db: Session, 
        user_id: int, 
        document_id: int
    ) -> DocumentProcessingResponse:
        """Get document processing status"""
        try:
            doc = db.query(KnowledgeDocument).filter(
                and_(
                    KnowledgeDocument.id == document_id,
                    KnowledgeDocument.user_id == user_id
                )
            ).first()
            
            if not doc:
                raise ValueError("Document not found")
            
            return DocumentProcessingResponse(
                document_id=doc.id,
                knowledge_base_id=doc.knowledge_base_id,
                filename=doc.filename,
                status=doc.processing_status,
                chunks_created=doc.chunk_count or 0,
                processing_time=0.0,  # Calculate from timestamps
                error_message=doc.error_message,
                created_at=doc.created_at,
                processed_at=doc.processed_at
            )
            
        except Exception as e:
            logger.error(f"Error getting processing status: {e}")
            raise

    def health_check(self) -> Dict[str, Any]:
        """Check RAG service health"""
        return {
            "status": "healthy",
            "embedding_model_loaded": self.embedding_model is not None,
            "vector_stores_count": len(self.vector_stores),
            "openai_available": bool(settings.OPENAI_API_KEY)
        }

# Create global instance
rag_service = RAGService()