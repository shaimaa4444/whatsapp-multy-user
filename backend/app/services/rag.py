#!/usr/bin/env python3
"""
RAG (Retrieval-Augmented Generation) Service
Handles knowledge base management, document processing, and RAG queries
"""

import asyncio
import json
import time
from typing import List, Dict, Any, Optional, Union, Tuple
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, desc

from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.file import File, FileKnowledgeBase
from app.models.user import User
from app.schemas.ai import (
    RAGQueryResponse,
    KnowledgeBaseSearchResult,
    KnowledgeBaseSearchResponse,
    EmbeddingResponse
)
from app.core.clients import vector_db_client as VectorDBClient
from app.core.clients import openai_client as EmbeddingClient
from app.services.file import FileService

settings = get_settings()
logger = get_logger(__name__)


class RAGService:
    """RAG service for knowledge base management and retrieval"""
    
    def __init__(self, db: Optional[AsyncSession] = None):
        self.db = db
        self.settings = settings
        self.logger = logger
        
        # Initialize clients
        self.vector_db = VectorDBClient
        self.embedding_client = EmbeddingClient
        self.file_service = FileService(db) if db else None
    
    async def query_knowledge_base(
        self,
        query: str,
        knowledge_base_id: int,
        user_id: int,
        top_k: int = 5,
        similarity_threshold: float = 0.7,
        include_metadata: bool = True
    ) -> RAGQueryResponse:
        """Query knowledge base using RAG"""
        start_time = time.time()
        
        try:
            # Verify knowledge base ownership
            if not await self._verify_knowledge_base_access(knowledge_base_id, user_id):
                raise ValueError("Access denied to knowledge base")
            
            # Get knowledge base info
            kb_info = await self._get_knowledge_base_info(knowledge_base_id)
            if not kb_info:
                raise ValueError("Knowledge base not found")
            
            # Generate query embedding
            query_embedding = await self.embedding_client.create_embedding(query)
            
            # Search vector database
            search_results = await self.vector_db.similarity_search(
                collection_name=f"kb_{knowledge_base_id}",
                query_vector=query_embedding,
                top_k=top_k,
                filter_metadata={"user_id": user_id}
            )
            
            # Filter by similarity threshold
            filtered_results = [
                result for result in search_results 
                if result.get('score', 0) >= similarity_threshold
            ]
            
            # Prepare context from retrieved documents
            context_documents = []
            for result in filtered_results:
                context_documents.append({
                    "content": result.get('content', ''),
                    "metadata": result.get('metadata', {}),
                    "score": result.get('score', 0),
                    "source": result.get('metadata', {}).get('source', 'Unknown')
                })
            
            # Generate response using AI with retrieved context
            ai_response = await self._generate_rag_response(
                query=query,
                context_documents=context_documents,
                knowledge_base_name=kb_info.get('name', 'Unknown')
            )
            
            processing_time = time.time() - start_time
            
            # Log RAG usage
            await self._log_rag_usage(
                user_id=user_id,
                knowledge_base_id=knowledge_base_id,
                query=query,
                documents_retrieved=len(filtered_results),
                processing_time=processing_time
            )
            
            return RAGQueryResponse(
                response=ai_response,
                sources=context_documents,
                knowledge_base_id=knowledge_base_id,
                documents_retrieved=len(filtered_results),
                processing_time=processing_time,
                metadata={
                    "similarity_threshold": similarity_threshold,
                    "top_k": top_k,
                    "knowledge_base_name": kb_info.get('name')
                }
            )
            
        except Exception as e:
            self.logger.error(f"Error in RAG query: {str(e)}")
            raise
    
    async def add_document_to_knowledge_base(
        self,
        knowledge_base_id: int,
        file_id: int,
        user_id: int,
        chunk_size: int = 1000,
        chunk_overlap: int = 200
    ) -> Dict[str, Any]:
        """Add document to knowledge base"""
        try:
            # Verify access
            if not await self._verify_knowledge_base_access(knowledge_base_id, user_id):
                raise ValueError("Access denied to knowledge base")
            
            # Get file info
            file_info = await self._get_file_info(file_id, user_id)
            if not file_info:
                raise ValueError("File not found or access denied")
            
            # Process document
            chunks = await self._process_document(
                file_path=file_info['file_path'],
                file_type=file_info['file_type'],
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap
            )
            
            # Generate embeddings for chunks
            embeddings = []
            for chunk in chunks:
                embedding = await self.embedding_client.create_embedding(chunk['content'])
                embeddings.append(embedding)
            
            # Store in vector database
            collection_name = f"kb_{knowledge_base_id}"
            documents_added = 0
            
            for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
                metadata = {
                    "user_id": user_id,
                    "knowledge_base_id": knowledge_base_id,
                    "file_id": file_id,
                    "file_name": file_info['filename'],
                    "chunk_index": i,
                    "source": file_info['filename'],
                    "created_at": datetime.utcnow().isoformat()
                }
                
                await self.vector_db.add_document(
                    collection_name=collection_name,
                    document_id=f"file_{file_id}_chunk_{i}",
                    content=chunk['content'],
                    embedding=embedding,
                    metadata=metadata
                )
                documents_added += 1
            
            # Update knowledge base statistics
            await self._update_knowledge_base_stats(
                knowledge_base_id=knowledge_base_id,
                documents_added=documents_added,
                file_added=True
            )
            
            return {
                "success": True,
                "chunks_processed": len(chunks),
                "documents_added": documents_added,
                "file_name": file_info['filename']
            }
            
        except Exception as e:
            self.logger.error(f"Error adding document to knowledge base: {str(e)}")
            raise
    
    async def create_knowledge_base(
        self,
        name: str,
        description: str,
        user_id: int,
        is_public: bool = False
    ) -> Dict[str, Any]:
        """Create new knowledge base"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            # Create knowledge base record
            knowledge_base = FileKnowledgeBase(
                name=name,
                description=description,
                user_id=user_id,
                is_public=is_public,
                document_count=0,
                total_chunks=0,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            
            self.db.add(knowledge_base)
            await self.db.commit()
            await self.db.refresh(knowledge_base)
            
            # Create vector collection
            collection_name = f"kb_{knowledge_base.id}"
            await self.vector_db.create_collection(
                collection_name=collection_name,
                dimension=self.embedding_client.embedding_dimension
            )
            
            return {
                "id": knowledge_base.id,
                "name": knowledge_base.name,
                "description": knowledge_base.description,
                "created_at": knowledge_base.created_at,
                "collection_name": collection_name
            }
            
        except Exception as e:
            self.logger.error(f"Error creating knowledge base: {str(e)}")
            raise
    
    async def delete_knowledge_base(
        self,
        knowledge_base_id: int,
        user_id: int
    ) -> bool:
        """Delete knowledge base"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            # Verify ownership
            if not await self._verify_knowledge_base_ownership(knowledge_base_id, user_id):
                raise ValueError("Access denied")
            
            # Delete vector collection
            collection_name = f"kb_{knowledge_base_id}"
            await self.vector_db.delete_collection(collection_name)
            
            # Delete database record
            stmt = select(FileKnowledgeBase).where(
            and_(
                FileKnowledgeBase.id == knowledge_base_id,
                FileKnowledgeBase.user_id == user_id
                )
            )
            result = await self.db.execute(stmt)
            knowledge_base = result.scalar_one_or_none()
            
            if knowledge_base:
                await self.db.delete(knowledge_base)
                await self.db.commit()
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Error deleting knowledge base: {str(e)}")
            raise
    
    async def search_knowledge_base(
        self,
        knowledge_base_id: int,
        query: str,
        user_id: int,
        top_k: int = 10,
        similarity_threshold: float = 0.5
    ) -> KnowledgeBaseSearchResponse:
        """Search within knowledge base"""
        try:
            # Verify access
            if not await self._verify_knowledge_base_access(knowledge_base_id, user_id):
                raise ValueError("Access denied to knowledge base")
            
            # Generate query embedding
            query_embedding = await self.embedding_client.create_embedding(query)
            
            # Search vector database
            search_results = await self.vector_db.similarity_search(
                collection_name=f"kb_{knowledge_base_id}",
                query_vector=query_embedding,
                top_k=top_k,
                filter_metadata={"user_id": user_id}
            )
            
            # Filter and format results
            results = []
            for result in search_results:
                if result.get('score', 0) >= similarity_threshold:
                    results.append(
                        KnowledgeBaseSearchResult(
                            content=result.get('content', ''),
                            score=result.get('score', 0),
                            metadata=result.get('metadata', {}),
                            source=result.get('metadata', {}).get('source', 'Unknown'),
                            chunk_index=result.get('metadata', {}).get('chunk_index', 0)
                        )
                    )
            
            return KnowledgeBaseSearchResponse(
                query=query,
                results=results,
                total_results=len(results),
                knowledge_base_id=knowledge_base_id,
                processing_time=0.0  # Would be calculated in real implementation
            )
            
        except Exception as e:
            self.logger.error(f"Error searching knowledge base: {str(e)}")
            raise
    
    async def reindex_knowledge_base(
        self,
        knowledge_base_id: int,
        user_id: int
    ) -> Dict[str, Any]:
        """Reindex knowledge base"""
        try:
            # Verify ownership
            if not await self._verify_knowledge_base_ownership(knowledge_base_id, user_id):
                raise ValueError("Access denied")
            
            # Get all files in knowledge base
            files = await self._get_knowledge_base_files(knowledge_base_id)
            
            # Clear existing vectors
            collection_name = f"kb_{knowledge_base_id}"
            await self.vector_db.clear_collection(collection_name)
            
            # Reprocess all files
            total_chunks = 0
            for file_info in files:
                result = await self.add_document_to_knowledge_base(
                    knowledge_base_id=knowledge_base_id,
                    file_id=file_info['id'],
                    user_id=user_id
                )
                total_chunks += result['chunks_processed']
            
            return {
                "success": True,
                "files_reprocessed": len(files),
                "total_chunks": total_chunks,
                "reindexed_at": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"Error reindexing knowledge base: {str(e)}")
            raise
    
    async def create_embedding(
        self,
        text: str,
        model: str = "text-embedding-ada-002"
    ) -> EmbeddingResponse:
        """Create text embedding"""
        try:
            start_time = time.time()
            
            # Generate embedding
            embedding = await self.embedding_client.create_embedding(
                text=text,
                model=model
            )
            
            processing_time = time.time() - start_time
            
            return EmbeddingResponse(
                embedding=embedding,
                model=model,
                tokens_used=len(text.split()),  # Rough estimate
                processing_time=processing_time
            )
            
        except Exception as e:
            self.logger.error(f"Error creating embedding: {str(e)}")
            raise
    
    # Private helper methods
    async def _verify_knowledge_base_access(
        self,
        knowledge_base_id: int,
        user_id: int
    ) -> bool:
        """Verify user has access to knowledge base"""
        if not self.db:
            return False
        
        try:
            stmt = select(FileKnowledgeBase).where(
                and_(
                    FileKnowledgeBase.id == knowledge_base_id,
                    or_(
                        FileKnowledgeBase.user_id == user_id,
                        FileKnowledgeBase.is_public == True
                    )
                )
            )
            result = await self.db.execute(stmt)
            return result.scalar_one_or_none() is not None
            
        except Exception as e:
            self.logger.error(f"Error verifying knowledge base access: {str(e)}")
            return False
    
    async def _verify_knowledge_base_ownership(
        self,
        knowledge_base_id: int,
        user_id: int
    ) -> bool:
        """Verify user owns knowledge base"""
        if not self.db:
            return False
        
        try:
            stmt = select(FileKnowledgeBase).where(
                and_(
                    FileKnowledgeBase.id == knowledge_base_id,
                    FileKnowledgeBase.user_id == user_id
                )
            )
            result = await self.db.execute(stmt)
            return result.scalar_one_or_none() is not None
            
        except Exception as e:
            self.logger.error(f"Error verifying knowledge base ownership: {str(e)}")
            return False
    
    async def _get_knowledge_base_info(self, knowledge_base_id: int) -> Optional[Dict[str, Any]]:
        """Get knowledge base information"""
        if not self.db:
            return None
        
        try:
            stmt = select(FileKnowledgeBase).where(FileKnowledgeBase.id == knowledge_base_id)
            result = await self.db.execute(stmt)
            kb = result.scalar_one_or_none()
            
            if kb:
                return {
                    "id": kb.id,
                    "name": kb.name,
                    "description": kb.description,
                    "document_count": kb.document_count,
                    "total_chunks": kb.total_chunks
                }
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error getting knowledge base info: {str(e)}")
            return None
    
    async def _get_file_info(self, file_id: int, user_id: int) -> Optional[Dict[str, Any]]:
        """Get file information"""
        if not self.db:
            return None
        
        try:
            stmt = select(File).where(
                and_(
                    File.id == file_id,
                    File.user_id == user_id
                )
            )
            result = await self.db.execute(stmt)
            file = result.scalar_one_or_none()
            
            if file:
                return {
                    "id": file.id,
                    "filename": file.filename,
                    "file_path": file.file_path,
                    "file_type": file.file_type,
                    "file_size": file.file_size
                }
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error getting file info: {str(e)}")
            return None
    
    async def _process_document(
        self,
        file_path: str,
        file_type: str,
        chunk_size: int = 1000,
        chunk_overlap: int = 200
    ) -> List[Dict[str, Any]]:
        """Process document into chunks"""
        try:
            if not self.file_service:
                raise ValueError("File service not available")
            
            # Extract text from file
            text_content = await self.file_service.extract_text_from_file(
                file_path=file_path,
                file_type=file_type
            )
            
            # Split into chunks
            chunks = self._split_text_into_chunks(
                text=text_content,
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap
            )
            
            return chunks
            
        except Exception as e:
            self.logger.error(f"Error processing document: {str(e)}")
            raise
    
    def _split_text_into_chunks(
        self,
        text: str,
        chunk_size: int = 1000,
        chunk_overlap: int = 200
    ) -> List[Dict[str, Any]]:
        """Split text into overlapping chunks"""
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + chunk_size
            chunk_text = text[start:end]
            
            # Try to break at sentence boundary
            if end < len(text):
                last_period = chunk_text.rfind('.')
                last_newline = chunk_text.rfind('\n')
                break_point = max(last_period, last_newline)
                
                if break_point > start + chunk_size // 2:
                    chunk_text = text[start:start + break_point + 1]
                    end = start + break_point + 1
            
            chunks.append({
                "content": chunk_text.strip(),
                "start_index": start,
                "end_index": end,
                "length": len(chunk_text.strip())
            })
            
            start = end - chunk_overlap
            if start >= len(text):
                break
        
        return chunks
    
    async def _generate_rag_response(
        self,
        query: str,
        context_documents: List[Dict[str, Any]],
        knowledge_base_name: str
    ) -> str:
        """Generate AI response using retrieved context"""
        try:
            # Import AI service to avoid circular imports
            from app.services.ai import AIService
            
            ai_service = AIService()
            
            # Prepare context
            context_text = "\n\n".join([
                f"المصدر: {doc['source']}\nالمحتوى: {doc['content']}"
                for doc in context_documents
            ])
            
            # Prepare system prompt for RAG
            system_prompt = (
                f"أنت مساعد ذكي يجيب على الأسئلة بناءً على المعلومات المتوفرة في قاعدة المعرفة '{knowledge_base_name}'. "
                "استخدم فقط المعلومات المقدمة في السياق للإجابة على السؤال. "
                "إذا لم تجد إجابة في السياق المقدم، قل ذلك بوضوح."
            )
            
            # Prepare query with context
            query_with_context = f"السياق:\n{context_text}\n\nالسؤال: {query}"
            
            # Get AI response
            response = await ai_service.process_query(
                query=query_with_context,
                user_id=0,  # System query
                system_prompt=system_prompt,
                temperature=0.3,  # Lower temperature for more factual responses
                max_tokens=1000
            )
            
            return response.response
            
        except Exception as e:
            self.logger.error(f"Error generating RAG response: {str(e)}")
            return "عذراً، حدث خطأ أثناء معالجة استفسارك."
    
    async def _update_knowledge_base_stats(
        self,
        knowledge_base_id: int,
        documents_added: int = 0,
        file_added: bool = False
    ):
        """Update knowledge base statistics"""
        if not self.db:
            return
        
        try:
            stmt = select(FileKnowledgeBase).where(FileKnowledgeBase.id == knowledge_base_id)
            result = await self.db.execute(stmt)
            kb = result.scalar_one_or_none()
            
            if kb:
                kb.total_chunks += documents_added
                if file_added:
                    kb.document_count += 1
                kb.updated_at = datetime.utcnow()
                
                await self.db.commit()
                
        except Exception as e:
            self.logger.error(f"Error updating knowledge base stats: {str(e)}")
    
    async def _get_knowledge_base_files(self, knowledge_base_id: int) -> List[Dict[str, Any]]:
        """Get all files in knowledge base"""
        if not self.db:
            return []
        
        try:
            # This would typically query a KnowledgeBaseFile association table
            # For now, return empty list
            return []
            
        except Exception as e:
            self.logger.error(f"Error getting knowledge base files: {str(e)}")
            return []
    
    async def _log_rag_usage(
        self,
        user_id: int,
        knowledge_base_id: int,
        query: str,
        documents_retrieved: int,
        processing_time: float
    ):
        """Log RAG usage for analytics"""
        try:
            # This would typically insert into a RAGUsageLog table
            self.logger.info(
                f"RAG Usage - User: {user_id}, KB: {knowledge_base_id}, "
                f"Docs: {documents_retrieved}, Time: {processing_time:.2f}s"
            )
            
        except Exception as e:
            self.logger.error(f"Error logging RAG usage: {str(e)}")