import cv2
import numpy as np
import pytesseract
import easyocr
from PIL import Image
import PyPDF2
import io
import logging
from typing import List, Union, Optional
import tempfile
import os

logger = logging.getLogger(__name__)

class OCRService:
    def __init__(self):
        self._easyocr_reader = None
        
    def _get_easyocr_reader(self):
        if self._easyocr_reader is None:
            self._easyocr_reader = easyocr.Reader(['pt', 'en'])
        return self._easyocr_reader
        
    async def extract_text_from_files(self, files: List[bytes], file_names: List[str]) -> List[dict]:
        results = []
        
        for file_content, file_name in zip(files, file_names):
            try:
                if file_name.lower().endswith('.pdf'):
                    text = await self._extract_from_pdf(file_content)
                elif file_name.lower().endswith(('.jpg', '.jpeg', '.png')):
                    text = await self._extract_from_image(file_content)
                else:
                    logger.warning(f"Unsupported file type: {file_name}")
                    continue
                    
                results.append({
                    'file_name': file_name,
                    'extracted_text': text,
                    'success': True
                })
                
            except Exception as e:
                logger.error(f"Error processing {file_name}: {str(e)}")
                results.append({
                    'file_name': file_name,
                    'extracted_text': '',
                    'success': False,
                    'error': str(e)
                })
                
        return results
    
    async def _extract_from_pdf(self, file_content: bytes) -> str:
        text = ""
        try:
            pdf_file = io.BytesIO(file_content)
            pdf_reader = PyPDF2.PdfReader(pdf_file)
            
            for page_num in range(len(pdf_reader.pages)):
                page = pdf_reader.pages[page_num]
                page_text = page.extract_text()
                if page_text.strip():
                    text += page_text + "\n"
                    
            if not text.strip():
                text = await self._pdf_to_image_ocr(file_content)
                
        except Exception as e:
            logger.error(f"Error extracting text from PDF: {str(e)}")
            text = await self._pdf_to_image_ocr(file_content)
            
        return text.strip()
    
    async def _pdf_to_image_ocr(self, file_content: bytes) -> str:
        try:
            import fitz
            pdf_document = fitz.open(stream=file_content, filetype="pdf")
            text = ""
            
            for page_num in range(len(pdf_document)):
                page = pdf_document.load_page(page_num)
                pix = page.get_pixmap()
                img_data = pix.tobytes("png")
                
                page_text = await self._extract_from_image(img_data)
                text += page_text + "\n"
                
            pdf_document.close()
            return text.strip()
            
        except ImportError:
            logger.warning("PyMuPDF not available, using alternative PDF processing")
            return ""
        except Exception as e:
            logger.error(f"Error in PDF to image OCR: {str(e)}")
            return ""
    
    async def _extract_from_image(self, file_content: bytes) -> str:
        try:
            image = Image.open(io.BytesIO(file_content))
            
            image_cv = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
            
            text_tesseract = self._tesseract_ocr(image_cv)
            text_easyocr = self._easyocr_extract(image_cv)
            
            if len(text_tesseract) > len(text_easyocr):
                return text_tesseract
            else:
                return text_easyocr
                
        except Exception as e:
            logger.error(f"Error extracting text from image: {str(e)}")
            return ""
    
    def _tesseract_ocr(self, image: np.ndarray) -> str:
        try:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            
            processed = cv2.medianBlur(gray, 3)
            processed = cv2.threshold(processed, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
            
            custom_config = r'--oem 3 --psm 6 -l por+eng'
            text = pytesseract.image_to_string(processed, config=custom_config)
            
            return text.strip()
        except Exception as e:
            logger.error(f"Tesseract OCR error: {str(e)}")
            return ""
    
    def _easyocr_extract(self, image: np.ndarray) -> str:
        try:
            results = self._get_easyocr_reader().readtext(image)
            text = " ".join([result[1] for result in results])
            return text.strip()
        except Exception as e:
            logger.error(f"EasyOCR error: {str(e)}")
            return ""
    
    def preprocess_image(self, image: np.ndarray) -> np.ndarray:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        denoised = cv2.fastNlMeansDenoising(gray)
        
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
        enhanced = clahe.apply(denoised)
        
        _, binary = cv2.threshold(enhanced, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        return binary