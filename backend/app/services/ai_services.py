import openai
import asyncio
import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func
import json
import re
from textblob import TextBlob
from langdetect import detect, detect_langs
import spacy
from transformers import pipeline
import tiktoken

from ..core.config import settings
from ..models.user import User
from ..models.conversation import Conversation
from ..models.message import Message
from ..models.ai_usage import AIUsage, AISettings
from ..schemas.ai import AIModel
from ..schemas.ai_services import AIUsageStats
from ..schemas.ai_services import (
    ChatCompletionRequest, ChatCompletionResponse, AIAnalysisRequest,
    AIAnalysisResponse, SentimentAnalysisResponse, LanguageDetectionResponse,
    IntentClassificationResponse, EntityExtractionResponse, TextSummaryResponse,
    ConversationAnalysisResponse, AutoResponseResponse, AIRecommendationResponse,
    AISettingsUpdate, AISettingsResponse, AIUsageResponse, AIModelResponse,
    SentimentType, IntentType, EntityType, AnalysisType
)

logger = logging.getLogger(__name__)

class AIService:
    def __init__(self):
        self.openai_client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.models_cache = {}
        self.usage_cache = {}
        
        # Initialize NLP models
        try:
            self.nlp_ar = spacy.load("ar_core_news_sm")
        except OSError:
            logger.warning("Arabic spaCy model not found, using English model")
            self.nlp_ar = None
            
        try:
            self.nlp_en = spacy.load("en_core_web_sm")
        except OSError:
            logger.warning("English spaCy model not found")
            self.nlp_en = None
            
        # Initialize sentiment analysis pipeline
        try:
            self.sentiment_pipeline = pipeline(
                "sentiment-analysis",
                model="cardiffnlp/twitter-xlm-roberta-base-sentiment",
                return_all_scores=True
            )
        except Exception as e:
            logger.warning(f"Failed to load sentiment model: {e}")
            self.sentiment_pipeline = None
            
        # Initialize intent classification pipeline
        try:
            self.intent_pipeline = pipeline(
                "zero-shot-classification",
                model="facebook/bart-large-mnli"
            )
        except Exception as e:
            logger.warning(f"Failed to load intent model: {e}")
            self.intent_pipeline = None

    async def create_chat_completion(
        self, 
        db: Session, 
        user_id: int, 
        request: ChatCompletionRequest
    ) -> ChatCompletionResponse:
        """Create chat completion using OpenAI API"""
        try:
            # Get user settings
            user_settings = self.get_user_ai_settings(db, user_id)
            
            # Use user's preferred model or default
            model = request.model or user_settings.default_model or "gpt-3.5-turbo"
            
            # Apply user settings
            completion_params = {
                "model": model,
                "messages": [msg.dict() for msg in request.messages],
                "temperature": request.temperature or user_settings.temperature or 0.7,
                "max_tokens": request.max_tokens or user_settings.max_tokens or 1000,
                "top_p": request.top_p or user_settings.top_p or 1.0,
                "frequency_penalty": request.frequency_penalty or user_settings.frequency_penalty or 0.0,
                "presence_penalty": request.presence_penalty or user_settings.presence_penalty or 0.0,
                "stream": request.stream,
                "user": str(user_id)
            }
            
            if request.stop:
                completion_params["stop"] = request.stop
            if request.functions:
                completion_params["functions"] = request.functions
            if request.function_call:
                completion_params["function_call"] = request.function_call
                
            # Create completion
            response = await self.openai_client.chat.completions.create(**completion_params)
            
            # Convert to our response format
            return ChatCompletionResponse(
                id=response.id,
                object=response.object,
                created=response.created,
                model=response.model,
                choices=[
                    {
                        "index": choice.index,
                        "message": {
                            "role": choice.message.role,
                            "content": choice.message.content or "",
                            "function_call": choice.message.function_call.dict() if choice.message.function_call else None
                        },
                        "finish_reason": choice.finish_reason
                    }
                    for choice in response.choices
                ],
                usage={
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens,
                    "cost": self.calculate_cost(model, response.usage.total_tokens)
                },
                system_fingerprint=response.system_fingerprint
            )
            
        except Exception as e:
            logger.error(f"Error creating chat completion: {e}")
            raise

    async def analyze_text(
        self, 
        db: Session, 
        user_id: int, 
        request: AIAnalysisRequest
    ) -> AIAnalysisResponse:
        """Analyze text using various AI techniques"""
        start_time = datetime.utcnow()
        results = {
            "text": request.text,
            "entities": [],
            "keywords": [],
            "topics": [],
            "processing_time": 0.0,
            "model_used": "multi-model",
            "created_at": start_time,
            "confidence": 0.0
        }
        
        try:
            # Language detection
            if AnalysisType.LANGUAGE in request.analysis_types:
                language_result = await self.detect_language(db, user_id, request.text)
                results["language"] = {
                    "language": language_result.language,
                    "confidence": language_result.confidence,
                    "iso_code": language_result.iso_code
                }
            
            # Sentiment analysis
            if AnalysisType.SENTIMENT in request.analysis_types:
                sentiment_result = await self.analyze_sentiment(
                    db, user_id, request.text, request.language
                )
                results["sentiment"] = {
                    "sentiment": sentiment_result.sentiment,
                    "confidence": sentiment_result.confidence,
                    "scores": sentiment_result.scores
                }
            
            # Intent classification
            if AnalysisType.INTENT in request.analysis_types:
                intent_result = await self.classify_intent(db, user_id, {
                    "text": request.text,
                    "language": request.language,
                    "context": request.context
                })
                results["intent"] = {
                    "intent": intent_result.intent,
                    "confidence": intent_result.confidence,
                    "entities": []
                }
            
            # Entity extraction
            if AnalysisType.ENTITIES in request.analysis_types:
                entities_result = await self.extract_entities(db, user_id, {
                    "text": request.text,
                    "language": request.language
                })
                results["entities"] = [
                    {
                        "text": entity.text,
                        "label": entity.label,
                        "confidence": entity.confidence,
                        "start": entity.start,
                        "end": entity.end,
                        "metadata": entity.metadata
                    }
                    for entity in entities_result.entities
                ]
            
            # Keywords extraction
            if AnalysisType.KEYWORDS in request.analysis_types:
                keywords = self.extract_keywords(request.text, request.language)
                results["keywords"] = keywords
            
            # Topic modeling
            if AnalysisType.TOPICS in request.analysis_types:
                topics = self.extract_topics(request.text, request.language)
                results["topics"] = topics
            
            # Summary
            if AnalysisType.SUMMARY in request.analysis_types:
                summary_result = await self.summarize_text(db, user_id, {
                    "text": request.text,
                    "language": request.language,
                    "summary_type": "extractive",
                    "max_length": 200
                })
                results["summary"] = summary_result.summary
            
            # Calculate overall confidence
            confidences = []
            if "sentiment" in results:
                confidences.append(results["sentiment"]["confidence"])
            if "intent" in results:
                confidences.append(results["intent"]["confidence"])
            if "language" in results:
                confidences.append(results["language"]["confidence"])
            
            results["confidence"] = sum(confidences) / len(confidences) if confidences else 0.0
            
            # Calculate processing time
            end_time = datetime.utcnow()
            results["processing_time"] = (end_time - start_time).total_seconds()
            
            return AIAnalysisResponse(**results)
            
        except Exception as e:
            logger.error(f"Error analyzing text: {e}")
            raise

    async def analyze_sentiment(
        self, 
        db: Session, 
        user_id: int, 
        text: str, 
        language: Optional[str] = None
    ) -> SentimentAnalysisResponse:
        """Analyze sentiment of text"""
        start_time = datetime.utcnow()
        
        try:
            if self.sentiment_pipeline:
                # Use transformer model
                results = self.sentiment_pipeline(text)
                
                # Convert to our format
                sentiment_map = {
                    "LABEL_0": SentimentType.NEGATIVE,
                    "LABEL_1": SentimentType.NEUTRAL,
                    "LABEL_2": SentimentType.POSITIVE,
                    "NEGATIVE": SentimentType.NEGATIVE,
                    "NEUTRAL": SentimentType.NEUTRAL,
                    "POSITIVE": SentimentType.POSITIVE
                }
                
                scores = {result["label"]: result["score"] for result in results[0]}
                best_result = max(results[0], key=lambda x: x["score"])
                sentiment = sentiment_map.get(best_result["label"], SentimentType.NEUTRAL)
                confidence = best_result["score"]
                
            else:
                # Fallback to TextBlob
                blob = TextBlob(text)
                polarity = blob.sentiment.polarity
                
                if polarity > 0.1:
                    sentiment = SentimentType.POSITIVE
                    confidence = min(polarity, 1.0)
                elif polarity < -0.1:
                    sentiment = SentimentType.NEGATIVE
                    confidence = min(abs(polarity), 1.0)
                else:
                    sentiment = SentimentType.NEUTRAL
                    confidence = 1.0 - abs(polarity)
                
                scores = {
                    "positive": max(0, polarity),
                    "negative": max(0, -polarity),
                    "neutral": 1.0 - abs(polarity)
                }
            
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            return SentimentAnalysisResponse(
                text=text,
                sentiment=sentiment,
                confidence=confidence,
                scores=scores,
                processing_time=processing_time,
                created_at=start_time
            )
            
        except Exception as e:
            logger.error(f"Error analyzing sentiment: {e}")
            raise

    async def detect_language(
        self, 
        db: Session, 
        user_id: int, 
        text: str
    ) -> LanguageDetectionResponse:
        """Detect language of text"""
        start_time = datetime.utcnow()
        
        try:
            # Use langdetect
            detected_langs = detect_langs(text)
            primary_lang = detected_langs[0]
            
            # Map language codes
            lang_map = {
                "ar": "Arabic",
                "en": "English",
                "fr": "French",
                "es": "Spanish",
                "de": "German",
                "it": "Italian",
                "pt": "Portuguese",
                "ru": "Russian",
                "zh": "Chinese",
                "ja": "Japanese",
                "ko": "Korean"
            }
            
            language_name = lang_map.get(primary_lang.lang, primary_lang.lang.title())
            
            alternatives = [
                {
                    "language": lang_map.get(lang.lang, lang.lang.title()),
                    "confidence": lang.prob,
                    "iso_code": lang.lang
                }
                for lang in detected_langs[1:6]  # Top 5 alternatives
            ]
            
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            return LanguageDetectionResponse(
                text=text,
                language=language_name,
                confidence=primary_lang.prob,
                iso_code=primary_lang.lang,
                alternatives=alternatives,
                processing_time=processing_time,
                created_at=start_time
            )
            
        except Exception as e:
            logger.error(f"Error detecting language: {e}")
            # Fallback to Arabic if detection fails
            return LanguageDetectionResponse(
                text=text,
                language="Arabic",
                confidence=0.5,
                iso_code="ar",
                alternatives=[],
                processing_time=0.0,
                created_at=start_time
            )

    async def classify_intent(
        self, 
        db: Session, 
        user_id: int, 
        request: Dict[str, Any]
    ) -> IntentClassificationResponse:
        """Classify intent of text"""
        start_time = datetime.utcnow()
        text = request["text"]
        
        try:
            # Define intent labels
            intent_labels = [
                "question", "request", "complaint", "compliment",
                "booking", "support", "sales", "information", "other"
            ]
            
            if self.intent_pipeline:
                # Use zero-shot classification
                result = self.intent_pipeline(text, intent_labels)
                
                intent_map = {
                    "question": IntentType.QUESTION,
                    "request": IntentType.REQUEST,
                    "complaint": IntentType.COMPLAINT,
                    "compliment": IntentType.COMPLIMENT,
                    "booking": IntentType.BOOKING,
                    "support": IntentType.SUPPORT,
                    "sales": IntentType.SALES,
                    "information": IntentType.INFORMATION,
                    "other": IntentType.OTHER
                }
                
                primary_intent = intent_map.get(result["labels"][0], IntentType.OTHER)
                confidence = result["scores"][0]
                
                alternatives = [
                    {
                        "intent": intent_map.get(label, IntentType.OTHER),
                        "confidence": score,
                        "entities": []
                    }
                    for label, score in zip(result["labels"][1:4], result["scores"][1:4])
                ]
                
            else:
                # Simple rule-based classification
                text_lower = text.lower()
                
                if any(word in text_lower for word in ["?", "how", "what", "when", "where", "why", "كيف", "ماذا", "متى", "أين", "لماذا"]):
                    primary_intent = IntentType.QUESTION
                    confidence = 0.8
                elif any(word in text_lower for word in ["please", "can you", "i need", "من فضلك", "أريد", "أحتاج"]):
                    primary_intent = IntentType.REQUEST
                    confidence = 0.7
                elif any(word in text_lower for word in ["problem", "issue", "complaint", "مشكلة", "شكوى"]):
                    primary_intent = IntentType.COMPLAINT
                    confidence = 0.7
                elif any(word in text_lower for word in ["thank", "great", "excellent", "شكرا", "ممتاز", "رائع"]):
                    primary_intent = IntentType.COMPLIMENT
                    confidence = 0.7
                elif any(word in text_lower for word in ["book", "reserve", "appointment", "حجز", "موعد"]):
                    primary_intent = IntentType.BOOKING
                    confidence = 0.7
                elif any(word in text_lower for word in ["help", "support", "assist", "مساعدة", "دعم"]):
                    primary_intent = IntentType.SUPPORT
                    confidence = 0.7
                elif any(word in text_lower for word in ["buy", "purchase", "price", "cost", "شراء", "سعر"]):
                    primary_intent = IntentType.SALES
                    confidence = 0.7
                else:
                    primary_intent = IntentType.OTHER
                    confidence = 0.5
                
                alternatives = []
            
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            return IntentClassificationResponse(
                text=text,
                intent=primary_intent,
                confidence=confidence,
                alternatives=alternatives,
                entities=[],
                processing_time=processing_time,
                created_at=start_time
            )
            
        except Exception as e:
            logger.error(f"Error classifying intent: {e}")
            raise

    async def extract_entities(
        self, 
        db: Session, 
        user_id: int, 
        request: Dict[str, Any]
    ) -> EntityExtractionResponse:
        """Extract entities from text"""
        start_time = datetime.utcnow()
        text = request["text"]
        language = request.get("language", "ar")
        
        try:
            entities = []
            
            # Choose appropriate NLP model
            nlp = self.nlp_ar if language == "ar" and self.nlp_ar else self.nlp_en
            
            if nlp:
                doc = nlp(text)
                
                entity_map = {
                    "PERSON": EntityType.PERSON,
                    "ORG": EntityType.ORGANIZATION,
                    "GPE": EntityType.LOCATION,
                    "LOC": EntityType.LOCATION,
                    "DATE": EntityType.DATE,
                    "TIME": EntityType.TIME,
                    "MONEY": EntityType.MONEY,
                    "PRODUCT": EntityType.PRODUCT
                }
                
                for ent in doc.ents:
                    entity_type = entity_map.get(ent.label_, EntityType.PERSON)
                    entities.append({
                        "text": ent.text,
                        "label": entity_type,
                        "confidence": 0.8,  # spaCy doesn't provide confidence scores
                        "start": ent.start_char,
                        "end": ent.end_char,
                        "metadata": {"spacy_label": ent.label_}
                    })
            
            # Extract additional entities using regex
            regex_entities = self.extract_regex_entities(text)
            entities.extend(regex_entities)
            
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            return EntityExtractionResponse(
                text=text,
                entities=entities,
                processing_time=processing_time,
                created_at=start_time
            )
            
        except Exception as e:
            logger.error(f"Error extracting entities: {e}")
            raise

    def extract_regex_entities(self, text: str) -> List[Dict[str, Any]]:
        """Extract entities using regex patterns"""
        entities = []
        
        # Phone numbers
        phone_pattern = r'\b(?:\+?966|0)?[5-9]\d{8}\b'
        for match in re.finditer(phone_pattern, text):
            entities.append({
                "text": match.group(),
                "label": EntityType.PHONE,
                "confidence": 0.9,
                "start": match.start(),
                "end": match.end(),
                "metadata": {"pattern": "phone"}
            })
        
        # Email addresses
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        for match in re.finditer(email_pattern, text):
            entities.append({
                "text": match.group(),
                "label": EntityType.EMAIL,
                "confidence": 0.95,
                "start": match.start(),
                "end": match.end(),
                "metadata": {"pattern": "email"}
            })
        
        # URLs
        url_pattern = r'https?://(?:[-\w.])+(?:[:\d]+)?(?:/(?:[\w/_.])*(?:\?(?:[\w&=%.])*)?(?:#(?:\w*))?)?'
        for match in re.finditer(url_pattern, text):
            entities.append({
                "text": match.group(),
                "label": EntityType.URL,
                "confidence": 0.95,
                "start": match.start(),
                "end": match.end(),
                "metadata": {"pattern": "url"}
            })
        
        # Money amounts (Arabic and English)
        money_pattern = r'\b(?:\d+(?:[.,]\d+)?\s*(?:ريال|درهم|دولار|جنيه|SAR|AED|USD|EGP)|\$\d+(?:[.,]\d+)?)\b'
        for match in re.finditer(money_pattern, text):
            entities.append({
                "text": match.group(),
                "label": EntityType.MONEY,
                "confidence": 0.85,
                "start": match.start(),
                "end": match.end(),
                "metadata": {"pattern": "money"}
            })
        
        return entities

    def extract_keywords(self, text: str, language: Optional[str] = None) -> List[Dict[str, Any]]:
        """Extract keywords from text"""
        try:
            # Simple keyword extraction using word frequency
            words = re.findall(r'\b\w+\b', text.lower())
            
            # Filter out common stop words
            stop_words = {
                "ar": {"في", "من", "إلى", "على", "هذا", "هذه", "التي", "الذي", "أن", "كان", "كانت"},
                "en": {"the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for", "of", "with", "by"}
            }
            
            lang_stop_words = stop_words.get(language, stop_words["en"])
            filtered_words = [word for word in words if word not in lang_stop_words and len(word) > 2]
            
            # Count word frequency
            word_freq = {}
            for word in filtered_words:
                word_freq[word] = word_freq.get(word, 0) + 1
            
            # Sort by frequency and return top keywords
            sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
            
            keywords = []
            for word, freq in sorted_words[:10]:  # Top 10 keywords
                relevance = min(freq / len(filtered_words), 1.0)
                keywords.append({
                    "keyword": word,
                    "relevance": relevance,
                    "frequency": freq
                })
            
            return keywords
            
        except Exception as e:
            logger.error(f"Error extracting keywords: {e}")
            return []

    def extract_topics(self, text: str, language: Optional[str] = None) -> List[Dict[str, Any]]:
        """Extract topics from text"""
        try:
            # Simple topic extraction based on keywords
            keywords = self.extract_keywords(text, language)
            
            # Group keywords into topics
            topics = []
            if keywords:
                # Create a simple topic based on top keywords
                top_keywords = [kw["keyword"] for kw in keywords[:5]]
                topic_name = " ".join(top_keywords[:3])
                
                topics.append({
                    "topic": topic_name,
                    "confidence": sum(kw["relevance"] for kw in keywords[:3]) / 3,
                    "keywords": top_keywords
                })
            
            return topics
            
        except Exception as e:
            logger.error(f"Error extracting topics: {e}")
            return []

    async def summarize_text(
        self, 
        db: Session, 
        user_id: int, 
        request: Dict[str, Any]
    ) -> TextSummaryResponse:
        """Summarize text"""
        start_time = datetime.utcnow()
        text = request["text"]
        
        try:
            # Use OpenAI for summarization
            messages = [
                {
                    "role": "system",
                    "content": "أنت مساعد ذكي متخصص في تلخيص النصوص. قم بتلخيص النص التالي بشكل موجز ومفيد."
                },
                {
                    "role": "user",
                    "content": f"لخص هذا النص:\n\n{text}"
                }
            ]
            
            response = await self.openai_client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=messages,
                max_tokens=request.get("max_length", 200),
                temperature=0.3
            )
            
            summary = response.choices[0].message.content
            compression_ratio = len(summary) / len(text)
            
            # Extract key points
            key_points = self.extract_key_points(text)
            
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            return TextSummaryResponse(
                original_text=text,
                summary=summary,
                summary_type=request.get("summary_type", "abstractive"),
                compression_ratio=compression_ratio,
                key_points=key_points,
                processing_time=processing_time,
                created_at=start_time
            )
            
        except Exception as e:
            logger.error(f"Error summarizing text: {e}")
            # Fallback to simple extractive summary
            sentences = text.split(". ")
            summary = ". ".join(sentences[:3]) + "." if len(sentences) > 3 else text
            
            return TextSummaryResponse(
                original_text=text,
                summary=summary,
                summary_type="extractive",
                compression_ratio=len(summary) / len(text),
                key_points=[],
                processing_time=0.1,
                created_at=start_time
            )

    def extract_key_points(self, text: str) -> List[str]:
        """Extract key points from text"""
        try:
            sentences = text.split(". ")
            # Simple heuristic: return first few sentences as key points
            return sentences[:3] if len(sentences) > 3 else sentences
        except Exception:
            return []

    async def analyze_conversation(
        self, 
        db: Session, 
        user_id: int, 
        request: Dict[str, Any]
    ) -> ConversationAnalysisResponse:
        """Analyze entire conversation"""
        start_time = datetime.utcnow()
        conversation_id = request["conversation_id"]
        
        try:
            # Get conversation messages
            messages = db.query(Message).filter(
                Message.conversation_id == conversation_id
            ).order_by(Message.created_at).all()
            
            if not messages:
                raise ValueError("No messages found in conversation")
            
            # Analyze each message
            sentiment_scores = []
            intents = []
            entities = []
            all_text = ""
            
            for message in messages:
                if message.content:
                    all_text += message.content + " "
                    
                    # Analyze sentiment
                    sentiment_result = await self.analyze_sentiment(
                        db, user_id, message.content
                    )
                    sentiment_scores.append(sentiment_result.confidence)
                    
                    # Classify intent
                    intent_result = await self.classify_intent(db, user_id, {
                        "text": message.content
                    })
                    intents.append(intent_result.intent)
                    
                    # Extract entities
                    entities_result = await self.extract_entities(db, user_id, {
                        "text": message.content
                    })
                    entities.extend(entities_result.entities)
            
            # Calculate overall sentiment
            overall_sentiment = await self.analyze_sentiment(db, user_id, all_text)
            
            # Find dominant intents
            intent_counts = {}
            for intent in intents:
                intent_counts[intent] = intent_counts.get(intent, 0) + 1
            
            dominant_intents = [
                {
                    "intent": intent,
                    "confidence": count / len(intents),
                    "entities": []
                }
                for intent, count in sorted(intent_counts.items(), key=lambda x: x[1], reverse=True)[:3]
            ]
            
            # Generate conversation summary
            summary_result = await self.summarize_text(db, user_id, {
                "text": all_text,
                "max_length": 300
            })
            
            # Extract topics
            topics = self.extract_topics(all_text)
            
            # Calculate customer satisfaction (simple heuristic)
            positive_sentiments = sum(1 for score in sentiment_scores if score > 0.6)
            satisfaction_score = positive_sentiments / len(sentiment_scores) if sentiment_scores else 0.5
            
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            return ConversationAnalysisResponse(
                conversation_id=conversation_id,
                total_messages=len(messages),
                analyzed_messages=len([m for m in messages if m.content]),
                overall_sentiment={
                    "sentiment": overall_sentiment.sentiment,
                    "confidence": overall_sentiment.confidence,
                    "scores": overall_sentiment.scores
                },
                dominant_intents=dominant_intents,
                key_entities=entities[:10],  # Top 10 entities
                conversation_summary=summary_result.summary,
                topics_discussed=topics,
                customer_satisfaction_score=satisfaction_score,
                resolution_status="pending",
                escalation_recommended=satisfaction_score < 0.3,
                processing_time=processing_time,
                created_at=start_time
            )
            
        except Exception as e:
            logger.error(f"Error analyzing conversation: {e}")
            raise

    async def generate_auto_response(
        self, 
        db: Session, 
        user_id: int, 
        request: Dict[str, Any]
    ) -> AutoResponseResponse:
        """Generate automatic response suggestion"""
        start_time = datetime.utcnow()
        message_text = request["message_text"]
        conversation_id = request["conversation_id"]
        
        try:
            # Get conversation context
            recent_messages = db.query(Message).filter(
                Message.conversation_id == conversation_id
            ).order_by(Message.created_at.desc()).limit(5).all()
            
            context = "\n".join([msg.content for msg in reversed(recent_messages) if msg.content])
            
            # Analyze the incoming message
            intent_result = await self.classify_intent(db, user_id, {
                "text": message_text
            })
            
            sentiment_result = await self.analyze_sentiment(db, user_id, message_text)
            
            # Generate response based on intent and sentiment
            response_prompt = self.build_response_prompt(
                message_text, context, intent_result.intent, 
                sentiment_result.sentiment, request.get("response_tone", "professional")
            )
            
            messages = [
                {
                    "role": "system",
                    "content": "أنت مساعد خدمة عملاء محترف. قم بإنشاء رد مناسب ومفيد للعميل."
                },
                {
                    "role": "user",
                    "content": response_prompt
                }
            ]
            
            response = await self.openai_client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=messages,
                max_tokens=300,
                temperature=0.7
            )
            
            suggested_response = response.choices[0].message.content
            
            # Generate alternative responses
            alternative_responses = await self.generate_alternative_responses(
                message_text, intent_result.intent, sentiment_result.sentiment
            )
            
            # Suggest actions
            suggested_actions = self.suggest_actions(intent_result.intent, sentiment_result.sentiment)
            
            # Determine if human review is needed
            requires_review = (
                sentiment_result.sentiment == SentimentType.NEGATIVE and 
                sentiment_result.confidence > 0.8
            ) or intent_result.intent == IntentType.COMPLAINT
            
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            return AutoResponseResponse(
                original_message=message_text,
                suggested_response=suggested_response,
                confidence=min(intent_result.confidence, sentiment_result.confidence),
                response_tone=request.get("response_tone", "professional"),
                alternative_responses=alternative_responses,
                suggested_actions=suggested_actions,
                requires_human_review=requires_review,
                processing_time=processing_time,
                created_at=start_time
            )
            
        except Exception as e:
            logger.error(f"Error generating auto response: {e}")
            raise

    def build_response_prompt(
        self, 
        message: str, 
        context: str, 
        intent: IntentType, 
        sentiment: SentimentType, 
        tone: str
    ) -> str:
        """Build prompt for response generation"""
        prompt = f"""رسالة العميل: {message}

السياق: {context}

نوع الرسالة: {intent.value}
المشاعر: {sentiment.value}
نبرة الرد المطلوبة: {tone}

قم بإنشاء رد مناسب ومفيد للعميل."""
        
        return prompt

    async def generate_alternative_responses(
        self, 
        message: str, 
        intent: IntentType, 
        sentiment: SentimentType
    ) -> List[str]:
        """Generate alternative response suggestions"""
        try:
            # Simple template-based alternatives
            alternatives = []
            
            if intent == IntentType.QUESTION:
                alternatives = [
                    "شكراً لسؤالك. سأساعدك في الحصول على المعلومات المطلوبة.",
                    "أقدر استفسارك. دعني أوضح لك الأمر.",
                    "سؤال ممتاز! إليك الإجابة التفصيلية."
                ]
            elif intent == IntentType.COMPLAINT:
                alternatives = [
                    "أعتذر عن هذه المشكلة. سأعمل على حلها فوراً.",
                    "أتفهم انزعاجك تماماً. دعني أساعدك في حل هذا الأمر.",
                    "شكراً لإبلاغنا بهذه المشكلة. سنتخذ الإجراءات اللازمة."
                ]
            elif intent == IntentType.COMPLIMENT:
                alternatives = [
                    "شكراً جزيلاً لكلماتك الطيبة! نقدر ثقتك بنا.",
                    "يسعدنا أن نكون عند حسن ظنك. شكراً لك!",
                    "تعليقك الإيجابي يحفزنا لتقديم الأفضل دائماً."
                ]
            else:
                alternatives = [
                    "شكراً لتواصلك معنا. كيف يمكنني مساعدتك؟",
                    "أهلاً بك! سأكون سعيداً لمساعدتك.",
                    "مرحباً! كيف يمكنني خدمتك اليوم؟"
                ]
            
            return alternatives[:3]
            
        except Exception as e:
            logger.error(f"Error generating alternatives: {e}")
            return []

    def suggest_actions(
        self, 
        intent: IntentType, 
        sentiment: SentimentType
    ) -> List[str]:
        """Suggest actions based on intent and sentiment"""
        actions = []
        
        if intent == IntentType.COMPLAINT:
            actions.extend([
                "تصعيد للمشرف",
                "إنشاء تذكرة دعم فني",
                "جدولة مكالمة متابعة"
            ])
        elif intent == IntentType.BOOKING:
            actions.extend([
                "إرسال رابط الحجز",
                "تأكيد التوفر",
                "إرسال تفاصيل الخدمة"
            ])
        elif intent == IntentType.SALES:
            actions.extend([
                "إرسال عرض سعر",
                "جدولة عرض تقديمي",
                "إرسال كتالوج المنتجات"
            ])
        
        if sentiment == SentimentType.NEGATIVE:
            actions.append("متابعة خاصة للعميل")
        elif sentiment == SentimentType.POSITIVE:
            actions.append("طلب تقييم الخدمة")
        
        return actions

    def get_user_ai_settings(self, db: Session, user_id: int) -> AISettingsResponse:
        """Get user's AI settings"""
        settings = db.query(AISettings).filter(AISettings.user_id == user_id).first()
        
        if not settings:
            # Create default settings
            settings = AISettings(
                user_id=user_id,
                default_model="gpt-3.5-turbo",
                temperature=0.7,
                max_tokens=1000,
                auto_response_enabled=False,
                sentiment_analysis_enabled=True,
                language_detection_enabled=True,
                response_language="ar"
            )
            db.add(settings)
            db.commit()
            db.refresh(settings)
        
        return AISettingsResponse(
            user_id=settings.user_id,
            default_model=settings.default_model,
            temperature=settings.temperature,
            max_tokens=settings.max_tokens,
            top_p=settings.top_p,
            frequency_penalty=settings.frequency_penalty,
            presence_penalty=settings.presence_penalty,
            auto_response_enabled=settings.auto_response_enabled,
            sentiment_analysis_enabled=settings.sentiment_analysis_enabled,
            language_detection_enabled=settings.language_detection_enabled,
            intent_classification_enabled=settings.intent_classification_enabled,
            entity_extraction_enabled=settings.entity_extraction_enabled,
            conversation_summary_enabled=settings.conversation_summary_enabled,
            rag_enabled=settings.rag_enabled,
            default_knowledge_base_id=settings.default_knowledge_base_id,
            response_language=settings.response_language,
            custom_instructions=settings.custom_instructions,
            safety_filters_enabled=settings.safety_filters_enabled,
            content_moderation_enabled=settings.content_moderation_enabled,
            created_at=settings.created_at,
            updated_at=settings.updated_at
        )

    def update_user_ai_settings(
        self, 
        db: Session, 
        user_id: int, 
        settings_data: AISettingsUpdate
    ) -> AISettingsResponse:
        """Update user's AI settings"""
        settings = db.query(AISettings).filter(AISettings.user_id == user_id).first()
        
        if not settings:
            settings = AISettings(user_id=user_id)
            db.add(settings)
        
        # Update fields
        for field, value in settings_data.dict(exclude_unset=True).items():
            setattr(settings, field, value)
        
        settings.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(settings)
        
        return self.get_user_ai_settings(db, user_id)

    def check_usage_limits(self, db: Session, user_id: int) -> Dict[str, Any]:
        """Check if user has exceeded usage limits"""
        try:
            # Get user's subscription and usage
            user = db.query(User).filter(User.id == user_id).first()
            if not user or not user.subscription:
                return {"allowed": False, "message": "No active subscription"}
            
            # Check monthly usage
            current_month = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            usage = db.query(func.sum(AIUsage.total_tokens)).filter(
                and_(
                    AIUsage.user_id == user_id,
                    AIUsage.created_at >= current_month
                )
            ).scalar() or 0
            
            # Get subscription limits
            subscription_limits = {
                "basic": 10000,
                "pro": 100000,
                "enterprise": 1000000
            }
            
            limit = subscription_limits.get(user.subscription.plan_name, 10000)
            
            if usage >= limit:
                return {
                    "allowed": False,
                    "message": f"Monthly usage limit exceeded ({usage}/{limit} tokens)"
                }
            
            return {
                "allowed": True,
                "usage": usage,
                "limit": limit,
                "remaining": limit - usage
            }
            
        except Exception as e:
            logger.error(f"Error checking usage limits: {e}")
            return {"allowed": True}  # Allow on error

    def update_usage_stats(
        self, 
        db: Session, 
        user_id: int, 
        operation_type: str, 
        usage_data: Dict[str, Any]
    ):
        """Update usage statistics"""
        try:
            usage_record = AIUsage(
                user_id=user_id,
                operation_type=operation_type,
                model_used=usage_data.get("model", "unknown"),
                prompt_tokens=usage_data.get("prompt_tokens", 0),
                completion_tokens=usage_data.get("completion_tokens", 0),
                total_tokens=usage_data.get("total_tokens", 0),
                cost=usage_data.get("cost", 0.0)
            )
            
            db.add(usage_record)
            db.commit()
            
        except Exception as e:
            logger.error(f"Error updating usage stats: {e}")

    def calculate_cost(self, model: str, tokens: int) -> float:
        """Calculate cost based on model and token usage"""
        # Pricing per 1K tokens (as of 2024)
        pricing = {
            "gpt-4": 0.03,
            "gpt-4-turbo": 0.01,
            "gpt-3.5-turbo": 0.002,
            "text-embedding-ada-002": 0.0001
        }
        
        rate = pricing.get(model, 0.002)  # Default to GPT-3.5 pricing
        return (tokens / 1000) * rate

    def get_available_models(self) -> List[AIModelResponse]:
        """Get available AI models"""
        models = [
            AIModelResponse(
                id="gpt-3.5-turbo",
                name="GPT-3.5 Turbo",
                provider="openai",
                type="chat",
                description="Fast and efficient model for most tasks",
                max_tokens=4096,
                cost_per_token=0.002,
                supports_streaming=True,
                supports_functions=True,
                languages=["ar", "en", "fr", "es"],
                is_enabled=True,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            ),
            AIModelResponse(
                id="gpt-4",
                name="GPT-4",
                provider="openai",
                type="chat",
                description="Most capable model for complex tasks",
                max_tokens=8192,
                cost_per_token=0.03,
                supports_streaming=True,
                supports_functions=True,
                languages=["ar", "en", "fr", "es", "de", "it"],
                is_enabled=True,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
        ]
        
        return models

    def health_check(self) -> Dict[str, Any]:
        """Check AI service health"""
        return {
            "status": "healthy",
            "openai_available": bool(settings.OPENAI_API_KEY),
            "nlp_models_loaded": {
                "arabic": self.nlp_ar is not None,
                "english": self.nlp_en is not None
            },
            "pipelines_loaded": {
                "sentiment": self.sentiment_pipeline is not None,
                "intent": self.intent_pipeline is not None
            }
        }

    def get_recommendations(
        self, 
        db: Session, 
        user_id: int, 
        conversation_id: Optional[int] = None, 
        limit: int = 5
    ) -> List[AIRecommendationResponse]:
        """Get AI recommendations for user"""
        recommendations = []
        
        try:
            # Get user's recent activity
            recent_messages = db.query(Message).filter(
                Message.user_id == user_id
            ).order_by(Message.created_at.desc()).limit(50).all()
            
            if not recent_messages:
                return recommendations
            
            # Analyze patterns and suggest improvements
            negative_sentiment_count = 0
            question_count = 0
            
            for message in recent_messages[:10]:  # Check last 10 messages
                if message.ai_analysis:
                    analysis = json.loads(message.ai_analysis)
                    if analysis.get("sentiment", {}).get("sentiment") == "negative":
                        negative_sentiment_count += 1
                    if analysis.get("intent", {}).get("intent") == "question":
                        question_count += 1
            
            # Generate recommendations based on patterns
            if negative_sentiment_count > 3:
                recommendations.append(AIRecommendationResponse(
                    type="sentiment_alert",
                    title="تحسين تجربة العملاء",
                    description="لوحظ ارتفاع في المشاعر السلبية للعملاء مؤخراً",
                    action="review_negative_conversations",
                    priority="high",
                    confidence=0.8,
                    created_at=datetime.utcnow()
                ))
            
            if question_count > 5:
                recommendations.append(AIRecommendationResponse(
                    type="knowledge_base",
                    title="إضافة أسئلة شائعة",
                    description="العملاء يطرحون أسئلة متكررة يمكن إضافتها لقاعدة المعرفة",
                    action="create_faq_entries",
                    priority="medium",
                    confidence=0.7,
                    created_at=datetime.utcnow()
                ))
            
            # Add general recommendations
            recommendations.append(AIRecommendationResponse(
                type="automation",
                title="تفعيل الردود التلقائية",
                description="يمكن تحسين سرعة الاستجابة بتفعيل الردود التلقائية",
                action="enable_auto_responses",
                priority="low",
                confidence=0.6,
                created_at=datetime.utcnow()
            ))
            
            return recommendations[:limit]
            
        except Exception as e:
            logger.error(f"Error getting recommendations: {e}")
            return recommendations

    def get_usage_statistics(
        self, 
        db: Session, 
        user_id: int, 
        period_days: int = 30
    ) -> AIUsageResponse:
        """Get AI usage statistics"""
        try:
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(days=period_days)
            prev_start_date = start_date - timedelta(days=period_days)
            
            # Current period usage
            current_usage = db.query(AIUsage).filter(
                and_(
                    AIUsage.user_id == user_id,
                    AIUsage.created_at >= start_date,
                    AIUsage.created_at <= end_date
                )
            ).all()
            
            # Previous period usage
            prev_usage = db.query(AIUsage).filter(
                and_(
                    AIUsage.user_id == user_id,
                    AIUsage.created_at >= prev_start_date,
                    AIUsage.created_at < start_date
                )
            ).all()
            
            def calculate_stats(usage_records):
                total_requests = len(usage_records)
                total_tokens = sum(u.total_tokens for u in usage_records)
                total_cost = sum(u.cost for u in usage_records)
                
                requests_by_type = {}
                tokens_by_model = {}
                cost_by_model = {}
                
                for usage in usage_records:
                    # Requests by type
                    requests_by_type[usage.operation_type] = requests_by_type.get(usage.operation_type, 0) + 1
                    
                    # Tokens by model
                    tokens_by_model[usage.model_used] = tokens_by_model.get(usage.model_used, 0) + usage.total_tokens
                    
                    # Cost by model
                    cost_by_model[usage.model_used] = cost_by_model.get(usage.model_used, 0) + usage.cost
                
                return {
                    "total_requests": total_requests,
                    "total_tokens": total_tokens,
                    "total_cost": total_cost,
                    "requests_by_type": requests_by_type,
                    "tokens_by_model": tokens_by_model,
                    "cost_by_model": cost_by_model
                }
            
            current_stats = calculate_stats(current_usage)
            prev_stats = calculate_stats(prev_usage)
            
            # Get user limits
            user = db.query(User).filter(User.id == user_id).first()
            subscription_limits = {
                "basic": {"tokens": 10000, "requests": 1000},
                "pro": {"tokens": 100000, "requests": 10000},
                "enterprise": {"tokens": 1000000, "requests": 100000}
            }
            
            plan_name = user.subscription.plan_name if user and user.subscription else "basic"
            limits = subscription_limits.get(plan_name, subscription_limits["basic"])
            
            remaining_quota = {
                "tokens": max(0, limits["tokens"] - current_stats["total_tokens"]),
                "requests": max(0, limits["requests"] - current_stats["total_requests"])
            }
            
            # Calculate next reset date (first day of next month)
            next_reset = (end_date.replace(day=1) + timedelta(days=32)).replace(day=1)
            
            return AIUsageResponse(
                user_id=user_id,
                period_start=start_date,
                period_end=end_date,
                current_period=current_stats,
                previous_period=prev_stats,
                usage_limits=limits,
                remaining_quota=remaining_quota,
                billing_cycle="monthly",
                next_reset_date=next_reset
            )
            
        except Exception as e:
            logger.error(f"Error getting usage statistics: {e}")
            raise

    # Additional helper methods for admin functionality
    def get_all_models(self, db: Session) -> List[AIModelResponse]:
        """Get all AI models (admin only)"""
        return self.get_available_models()

    def get_global_usage_stats(self, db: Session, period_days: int = 30) -> Dict[str, Any]:
        """Get global usage statistics (admin only)"""
        try:
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(days=period_days)
            
            usage_records = db.query(AIUsage).filter(
                AIUsage.created_at >= start_date
            ).all()
            
            total_users = db.query(func.count(func.distinct(AIUsage.user_id))).filter(
                AIUsage.created_at >= start_date
            ).scalar()
            
            total_requests = len(usage_records)
            total_tokens = sum(u.total_tokens for u in usage_records)
            total_cost = sum(u.cost for u in usage_records)
            
            return {
                "period_start": start_date,
                "period_end": end_date,
                "total_users": total_users,
                "total_requests": total_requests,
                "total_tokens": total_tokens,
                "total_cost": total_cost,
                "average_tokens_per_request": total_tokens / total_requests if total_requests > 0 else 0,
                "average_cost_per_request": total_cost / total_requests if total_requests > 0 else 0
            }
            
        except Exception as e:
            logger.error(f"Error getting global usage stats: {e}")
            raise

    def enable_model(self, db: Session, model_id: str) -> bool:
        """Enable AI model (admin only)"""
        # In a real implementation, this would update a models table
        return True

    def disable_model(self, db: Session, model_id: str) -> bool:
        """Disable AI model (admin only)"""
        # In a real implementation, this would update a models table
        return True

# Create global instance
ai_service = AIService()