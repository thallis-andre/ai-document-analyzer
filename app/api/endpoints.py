from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends, status
from fastapi.responses import JSONResponse
from typing import List, Optional
import time
import uuid
import logging
from datetime import datetime

from app.models.schemas import (
    DocumentUploadRequest, QueryResponse, SummaryResponse, 
    CurriculumSummary, LogEntry, HealthResponse
)
from app.services.ocr_service import OCRService
from app.database.mongodb import db

logger = logging.getLogger(__name__)

router = APIRouter()

ocr_service = OCRService()
_llm_service = None

def get_llm_service():
    global _llm_service
    if _llm_service is None:
        from app.services.llm_service import LLMService
        _llm_service = LLMService()
    return _llm_service

@router.post(
    "/analyze-curricula",
    response_model=Optional[QueryResponse | SummaryResponse],
    summary="Analisa currículos em PDF ou imagem",
    description="""
    Endpoint principal para análise de currículos. Aceita múltiplos arquivos (PDF/JPG/PNG) e:
    
    - **Com query**: Retorna os currículos mais adequados para a consulta específica
    - **Sem query**: Retorna um resumo de cada currículo
    
    Todos os processamentos são registrados no banco de dados para auditoria.
    """,
    responses={
        200: {
            "description": "Análise realizada com sucesso",
            "content": {
                "application/json": {
                    "examples": {
                        "query_response": {
                            "summary": "Resposta com query específica",
                            "value": {
                                "request_id": "123e4567-e89b-12d3-a456-426614174000",
                                "user_id": "fabio.recruiter",
                                "query": "Desenvolvedor Python com experiência em FastAPI",
                                "best_matches": [
                                    {
                                        "file_name": "curriculo_joao.pdf",
                                        "summary": "João Silva - Desenvolvedor Python com 3 anos de experiência",
                                        "score": 0.85,
                                        "relevance": "Palavras-chave encontradas: python, fastapi, desenvolvedor"
                                    }
                                ],
                                "justification": "João Silva apresenta o melhor match devido à experiência com Python e FastAPI",
                                "timestamp": "2024-01-15T10:30:00Z"
                            }
                        },
                        "summary_response": {
                            "summary": "Resposta com resumos automáticos",
                            "value": {
                                "request_id": "123e4567-e89b-12d3-a456-426614174001",
                                "user_id": "fabio.recruiter",
                                "summaries": [
                                    {
                                        "file_name": "curriculo_maria.pdf",
                                        "summary": "Maria Santos - Analista de Dados com MBA em Data Science",
                                        "extracted_text": "Texto completo extraído do currículo..."
                                    }
                                ],
                                "timestamp": "2024-01-15T10:35:00Z"
                            }
                        }
                    }
                }
            }
        },
        400: {"description": "Erro nos dados enviados"},
        422: {"description": "Erro de validação"},
        500: {"description": "Erro interno do servidor"}
    }
)
async def analyze_curricula(
    files: List[UploadFile] = File(..., description="Lista de arquivos PDF ou imagens (JPG/PNG)"),
    user_id: str = Form(..., description="ID do usuário solicitante"),
    query: Optional[str] = Form(None, description="Query para busca específica (opcional)"),
    request_id: Optional[str] = Form(None, description="ID da requisição (gerado automaticamente se não fornecido)")
):
    start_time = time.time()
    
    if not request_id:
        request_id = str(uuid.uuid4())
    
    if not files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Pelo menos um arquivo deve ser enviado"
        )
    
    if len(files) > 10:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Máximo de 10 arquivos permitido por requisição"
        )
    
    try:
        file_contents = []
        file_names = []
        
        for file in files:
            if not file.filename.lower().endswith(('.pdf', '.jpg', '.jpeg', '.png')):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Tipo de arquivo não suportado: {file.filename}"
                )
            
            content = await file.read()
            if len(content) > 50 * 1024 * 1024:  # 50MB limit
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Arquivo muito grande: {file.filename} (máximo 50MB)"
                )
            
            file_contents.append(content)
            file_names.append(file.filename)
        
        ocr_results = await ocr_service.extract_text_from_files(file_contents, file_names)
        
        curricula = []
        for result in ocr_results:
            if result['success'] and result['extracted_text'].strip():
                summary = await get_llm_service().generate_curriculum_summary(
                    result['extracted_text'], 
                    result['file_name']
                )
                curricula.append({
                    'file_name': result['file_name'],
                    'extracted_text': result['extracted_text'],
                    'summary': summary
                })
        
        if not curricula:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Não foi possível extrair texto de nenhum arquivo enviado"
            )
        
        processing_time = time.time() - start_time
        timestamp = datetime.now()
        
        if query and query.strip():
            analysis_result = await get_llm_service().find_best_match(curricula, query.strip())
            
            response = QueryResponse(
                request_id=request_id,
                user_id=user_id,
                query=query.strip(),
                best_matches=analysis_result['best_matches'],
                justification=analysis_result['justification'],
                timestamp=timestamp
            )
            
            log_data = {
                "request_id": request_id,
                "user_id": user_id,
                "timestamp": timestamp,
                "query": query.strip(),
                "result": response.dict(),
                "processing_time": processing_time,
                "files_processed": len(curricula),
                "success": True
            }
            
        else:
            curriculum_summaries = [
                CurriculumSummary(
                    file_name=curr['file_name'],
                    summary=curr['summary'],
                    extracted_text=curr['extracted_text']
                ) for curr in curricula
            ]
            
            response = SummaryResponse(
                request_id=request_id,
                user_id=user_id,
                summaries=curriculum_summaries,
                timestamp=timestamp
            )
            
            log_data = {
                "request_id": request_id,
                "user_id": user_id,
                "timestamp": timestamp,
                "query": None,
                "result": response.dict(),
                "processing_time": processing_time,
                "files_processed": len(curricula),
                "success": True
            }
        
        await db.insert_log(log_data)
        
        logger.info(f"Successfully processed {len(curricula)} curricula for user {user_id}")
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        processing_time = time.time() - start_time
        error_message = str(e)
        
        log_data = {
            "request_id": request_id,
            "user_id": user_id,
            "timestamp": datetime.now(),
            "query": query,
            "result": {"error": error_message},
            "processing_time": processing_time,
            "files_processed": 0,
            "success": False,
            "error_message": error_message
        }
        
        await db.insert_log(log_data)
        
        logger.error(f"Error processing curricula: {error_message}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro interno: {error_message}"
        )

@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Verifica status da aplicação",
    description="Endpoint para verificar se a aplicação e suas dependências estão funcionando corretamente."
)
async def health_check():
    try:
        db_health = await db.health_check()
        
        return HealthResponse(
            status="healthy" if db_health.get("status") == "healthy" else "degraded",
            timestamp=datetime.now()
        )
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Serviço indisponível: {str(e)}"
        )

@router.get(
    "/logs/{user_id}",
    summary="Busca logs por usuário",
    description="Retorna o histórico de processamentos de um usuário específico.",
    responses={
        200: {
            "description": "Lista de logs do usuário",
            "content": {
                "application/json": {
                    "example": [
                        {
                            "request_id": "123e4567-e89b-12d3-a456-426614174000",
                            "user_id": "fabio.recruiter",
                            "timestamp": "2024-01-15T10:30:00Z",
                            "query": "Desenvolvedor Python",
                            "processing_time": 2.5,
                            "files_processed": 3,
                            "success": True
                        }
                    ]
                }
            }
        }
    }
)
async def get_user_logs(user_id: str, limit: int = 50):
    try:
        if limit > 500:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Limite máximo de 500 registros"
            )
        
        logs = await db.get_logs_by_user(user_id, limit)
        return {"user_id": user_id, "logs": logs, "count": len(logs)}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving logs for user {user_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro ao buscar logs do usuário"
        )

@router.get(
    "/stats/{user_id}",
    summary="Estatísticas de uso por usuário",
    description="Retorna estatísticas de uso da aplicação para um usuário específico.",
    responses={
        200: {
            "description": "Estatísticas do usuário",
            "content": {
                "application/json": {
                    "example": {
                        "user_id": "fabio.recruiter",
                        "total_requests": 45,
                        "successful_requests": 43,
                        "failed_requests": 2,
                        "total_files_processed": 127,
                        "avg_processing_time": 2.3,
                        "queries_with_results": 30,
                        "summary_requests": 13
                    }
                }
            }
        }
    }
)
async def get_user_stats(user_id: str):
    try:
        stats = await db.get_usage_stats(user_id)
        stats["user_id"] = user_id
        return stats
        
    except Exception as e:
        logger.error(f"Error retrieving stats for user {user_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro ao buscar estatísticas do usuário"
        )