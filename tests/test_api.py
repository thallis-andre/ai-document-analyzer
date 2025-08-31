import pytest
import asyncio
import httpx
from fastapi.testclient import TestClient
from app.main import app
import io
import os

client = TestClient(app)

@pytest.fixture
def sample_pdf_content():
    # Simula conteúdo PDF para testes
    return b"%PDF-1.4\n1 0 obj\n<<\n/Type /Catalog\n/Pages 2 0 R\n>>\nendobj\n2 0 obj\n<<\n/Type /Pages\n/Kids [3 0 R]\n/Count 1\n>>\nendobj\n3 0 obj\n<<\n/Type /Page\n/Parent 2 0 R\n/MediaBox [0 0 612 792]\n>>\nendobj\nxref\n0 4\n0000000000 65535 f \n0000000009 00000 n \n0000000058 00000 n \n0000000115 00000 n \ntrailer\n<<\n/Size 4\n/Root 1 0 R\n>>\nstartxref\n174\n%%EOF"

@pytest.fixture
def sample_image_content():
    # Simula uma imagem PNG mínima para testes
    return b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\tpHYs\x00\x00\x0b\x13\x00\x00\x0b\x13\x01\x00\x9a\x9c\x18\x00\x00\x00\nIDATx\x9cc\xf8\x00\x00\x00\x01\x00\x01\x00\x00\x00\x00IEND\xaeB`\x82"

class TestHealthCheck:
    def test_health_endpoint(self):
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "timestamp" in data

class TestMainPage:
    def test_root_endpoint(self):
        response = client.get("/")
        assert response.status_code == 200
        assert "TechMatch" in response.text

class TestCurriculumAnalysis:
    def test_analyze_without_files(self):
        response = client.post(
            "/api/v1/analyze-curricula",
            data={"user_id": "test_user"}
        )
        assert response.status_code == 422  # Validation error - files required

    def test_analyze_without_user_id(self):
        files = {"files": ("test.pdf", b"fake pdf content", "application/pdf")}
        response = client.post(
            "/api/v1/analyze-curricula",
            files=files
        )
        assert response.status_code == 422  # Validation error - user_id required

    def test_analyze_unsupported_file_type(self):
        files = {"files": ("test.txt", b"some text content", "text/plain")}
        data = {"user_id": "test_user"}
        
        response = client.post(
            "/api/v1/analyze-curricula",
            files=files,
            data=data
        )
        assert response.status_code == 400
        assert "não suportado" in response.json()["detail"]

    def test_analyze_with_pdf_file(self, sample_pdf_content):
        files = {"files": ("curriculum.pdf", sample_pdf_content, "application/pdf")}
        data = {"user_id": "test_user"}
        
        response = client.post(
            "/api/v1/analyze-curricula",
            files=files,
            data=data
        )
        
        # Pode falhar se não conseguir extrair texto, mas deve processar a requisição
        assert response.status_code in [200, 400]

    def test_analyze_with_image_file(self, sample_image_content):
        files = {"files": ("curriculum.png", sample_image_content, "image/png")}
        data = {"user_id": "test_user"}
        
        response = client.post(
            "/api/v1/analyze-curricula",
            files=files,
            data=data
        )
        
        # Pode falhar se não conseguir extrair texto, mas deve processar a requisição
        assert response.status_code in [200, 400]

    def test_analyze_with_query(self, sample_pdf_content):
        files = {"files": ("curriculum.pdf", sample_pdf_content, "application/pdf")}
        data = {
            "user_id": "test_user",
            "query": "Desenvolvedor Python com experiência em FastAPI"
        }
        
        response = client.post(
            "/api/v1/analyze-curricula",
            files=files,
            data=data
        )
        
        # Pode falhar se não conseguir extrair texto, mas deve processar a requisição
        assert response.status_code in [200, 400]

    def test_analyze_multiple_files(self, sample_pdf_content, sample_image_content):
        files = [
            ("files", ("curriculum1.pdf", sample_pdf_content, "application/pdf")),
            ("files", ("curriculum2.png", sample_image_content, "image/png"))
        ]
        data = {"user_id": "test_user"}
        
        response = client.post(
            "/api/v1/analyze-curricula",
            files=files,
            data=data
        )
        
        assert response.status_code in [200, 400]

    def test_analyze_too_many_files(self, sample_pdf_content):
        files = [
            ("files", (f"curriculum{i}.pdf", sample_pdf_content, "application/pdf"))
            for i in range(15)  # Mais que o limite de 10
        ]
        data = {"user_id": "test_user"}
        
        response = client.post(
            "/api/v1/analyze-curricula",
            files=files,
            data=data
        )
        
        assert response.status_code == 400
        assert "Máximo de 10 arquivos" in response.json()["detail"]

class TestLogsAndStats:
    def test_get_user_logs(self):
        response = client.get("/api/v1/logs/test_user")
        assert response.status_code == 200
        data = response.json()
        assert "user_id" in data
        assert "logs" in data
        assert "count" in data

    def test_get_user_logs_with_limit(self):
        response = client.get("/api/v1/logs/test_user?limit=5")
        assert response.status_code == 200

    def test_get_user_logs_limit_too_high(self):
        response = client.get("/api/v1/logs/test_user?limit=1000")
        assert response.status_code == 400
        assert "Limite máximo" in response.json()["detail"]

    def test_get_user_stats(self):
        response = client.get("/api/v1/stats/test_user")
        assert response.status_code == 200
        data = response.json()
        assert "user_id" in data
        assert "total_requests" in data
        assert "successful_requests" in data

class TestDocumentation:
    def test_swagger_docs(self):
        response = client.get("/docs")
        assert response.status_code == 200
        assert "swagger" in response.text.lower()

    def test_redoc_docs(self):
        response = client.get("/redoc")
        assert response.status_code == 200
        assert "redoc" in response.text.lower()

    def test_openapi_json(self):
        response = client.get("/openapi.json")
        assert response.status_code == 200
        data = response.json()
        assert "openapi" in data
        assert "info" in data
        assert "paths" in data

class TestErrorHandling:
    def test_404_endpoint(self):
        response = client.get("/nonexistent-endpoint")
        assert response.status_code == 404

    def test_method_not_allowed(self):
        response = client.put("/api/v1/health")
        assert response.status_code == 405

if __name__ == "__main__":
    pytest.main([__file__, "-v"])