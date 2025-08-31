from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
import logging
import os
from contextlib import asynccontextmanager

from app.api.endpoints import router
from app.database.mongodb import db

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting Curriculum Analyzer API...")
    try:
        await db.connect()
        logger.info("Application startup complete")
        yield
    except Exception as e:
        logger.error(f"Startup error: {str(e)}")
        raise
    finally:
        logger.info("Shutting down application...")
        await db.disconnect()

app = FastAPI(
    title="TechMatch - Curriculum Analyzer AI",
    description="""
    ## Sistema Inteligente de Análise de Currículos

    Uma ferramenta automatizada para processar e analisar currículos usando OCR e Inteligência Artificial.

    ### Funcionalidades Principais:

    * **Processamento de Documentos**: Extração de texto de PDFs e imagens (JPG/PNG) usando OCR
    * **Análise Inteligente**: Geração de resumos automáticos e análise de adequação para vagas
    * **Consultas Personalizadas**: Busca pelos melhores currículos baseada em critérios específicos
    * **Auditoria Completa**: Registro de todas as operações para controle e análise de uso

    ### Como Usar:

    1. **Para Resumos Automáticos**: Envie os currículos sem especificar query
    2. **Para Busca Específica**: Envie os currículos junto com uma query descrevendo os requisitos da vaga

    ### Exemplo de Query:
    ```
    "Desenvolvedor Python com experiência em FastAPI e MongoDB, 
     conhecimento em Docker e metodologias ágeis"
    ```

    ### Tecnologias:
    - **OCR**: Tesseract + EasyOCR
    - **AI/ML**: Transformers + Sentence Transformers
    - **Base de Dados**: MongoDB
    - **API**: FastAPI + Swagger
    """,
    version="1.0.0",
    contact={
        "name": "TechMatch Support",
        "email": "fabio@techmatch.com.br"
    },
    license_info={
        "name": "MIT",
    },
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api/v1", tags=["Análise de Currículos"])

@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def root():
    return HTMLResponse(content="""
    <!DOCTYPE html>
    <html>
    <head>
        <title>TechMatch - Curriculum Analyzer AI</title>
        <meta charset="utf-8">
        <style>
            body {
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                line-height: 1.6;
                margin: 0;
                padding: 20px;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                min-height: 100vh;
            }
            .container {
                max-width: 800px;
                margin: 0 auto;
                background: rgba(255, 255, 255, 0.1);
                padding: 40px;
                border-radius: 15px;
                backdrop-filter: blur(10px);
                box-shadow: 0 8px 32px 0 rgba(31, 38, 135, 0.37);
            }
            h1 {
                text-align: center;
                color: #fff;
                margin-bottom: 30px;
                font-size: 2.5em;
                text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
            }
            .subtitle {
                text-align: center;
                font-size: 1.2em;
                margin-bottom: 40px;
                opacity: 0.9;
            }
            .features {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
                gap: 20px;
                margin: 40px 0;
            }
            .feature {
                background: rgba(255, 255, 255, 0.1);
                padding: 20px;
                border-radius: 10px;
                text-align: center;
            }
            .cta-buttons {
                display: flex;
                justify-content: center;
                gap: 20px;
                flex-wrap: wrap;
                margin-top: 40px;
            }
            .btn {
                display: inline-block;
                padding: 12px 30px;
                background: rgba(255, 255, 255, 0.2);
                color: white;
                text-decoration: none;
                border-radius: 25px;
                transition: all 0.3s ease;
                font-weight: bold;
                border: 2px solid rgba(255, 255, 255, 0.3);
            }
            .btn:hover {
                background: rgba(255, 255, 255, 0.3);
                transform: translateY(-2px);
                box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
            }
            .status {
                background: rgba(34, 197, 94, 0.2);
                border: 1px solid rgba(34, 197, 94, 0.3);
                padding: 10px;
                border-radius: 5px;
                text-align: center;
                margin: 20px 0;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🚀 TechMatch</h1>
            <div class="subtitle">Sistema Inteligente de Análise de Currículos</div>
            
            <div class="status">
                ✅ Sistema Online e Operacional
            </div>
            
            <div class="features">
                <div class="feature">
                    <h3>📄 OCR Avançado</h3>
                    <p>Extração de texto de PDFs e imagens com alta precisão usando Tesseract e EasyOCR</p>
                </div>
                <div class="feature">
                    <h3>🧠 Análise IA</h3>
                    <p>Processamento inteligente com modelos de linguagem para análise de adequação</p>
                </div>
                <div class="feature">
                    <h3>📊 Auditoria</h3>
                    <p>Registro completo de operações em MongoDB para controle e análise</p>
                </div>
                <div class="feature">
                    <h3>⚡ Performance</h3>
                    <p>API otimizada com processamento assíncrono e cache inteligente</p>
                </div>
            </div>
            
            <div class="cta-buttons">
                <a href="/docs" class="btn">📚 Documentação da API</a>
                <a href="/redoc" class="btn">📖 ReDoc</a>
                <a href="/api/v1/health" class="btn">🏥 Status do Sistema</a>
            </div>
            
            <div style="text-align: center; margin-top: 40px; opacity: 0.7;">
                <p>Desenvolvido para otimizar o processo de recrutamento do Fabio na TechMatch</p>
                <p><strong>Versão:</strong> 1.0.0 | <strong>Tecnologia:</strong> FastAPI + MongoDB + AI</p>
            </div>
        </div>
    </body>
    </html>
    """)

@app.middleware("http")
async def log_requests(request: Request, call_next):
    import time
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    
    logger.info(
        f"{request.method} {request.url} - "
        f"Status: {response.status_code} - "
        f"Time: {process_time:.2f}s"
    )
    
    return response

if __name__ == "__main__":
    import uvicorn
    
    port = int(os.getenv("PORT", 8000))
    host = os.getenv("HOST", "0.0.0.0")
    
    uvicorn.run(
        "main:app",
        host=host,
        port=port,
        reload=True if os.getenv("ENVIRONMENT") == "development" else False,
        workers=1
    )