import logging
from typing import List, Dict, Any, Optional
from transformers import AutoTokenizer, AutoModel, pipeline
import torch
from sentence_transformers import SentenceTransformer
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
import re

logger = logging.getLogger(__name__)

class LLMService:
    def __init__(self):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info(f"Using device: {self.device}")
        
        try:
            self.summarizer = pipeline(
                "summarization",
                model="neuralmind/bert-base-portuguese-cased",
                device=0 if self.device == "cuda" else -1
            )
        except:
            logger.warning("Portuguese summarizer not available, using English")
            self.summarizer = pipeline(
                "summarization",
                model="facebook/bart-large-cnn",
                device=0 if self.device == "cuda" else -1
            )
        
        try:
            self.sentence_model = SentenceTransformer('neuralmind/bert-base-portuguese-cased')
        except:
            logger.warning("Portuguese sentence transformer not available, using multilingual")
            self.sentence_model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
        
        try:
            self.qa_pipeline = pipeline(
                "text-generation",
                model="microsoft/DialoGPT-medium",
                device=0 if self.device == "cuda" else -1
            )
        except:
            logger.warning("QA pipeline not available, using fallback")
            self.qa_pipeline = None
    
    async def generate_curriculum_summary(self, text: str, file_name: str) -> str:
        try:
            if not text or len(text.strip()) < 50:
                return f"Documento {file_name}: Texto insuficiente para análise."
            
            cleaned_text = self._clean_text(text)
            
            if len(cleaned_text) > 1024:
                cleaned_text = cleaned_text[:1024]
            
            summary = self._extract_key_information(cleaned_text)
            
            return summary
            
        except Exception as e:
            logger.error(f"Error generating summary for {file_name}: {str(e)}")
            return f"Erro ao processar {file_name}: {str(e)}"
    
    def _clean_text(self, text: str) -> str:
        text = re.sub(r'\s+', ' ', text)
        text = re.sub(r'[^\w\s\-\.\,\;\:\(\)\@]', '', text)
        return text.strip()
    
    def _extract_key_information(self, text: str) -> str:
        """Gera um resumo inteligente do currículo"""
        info = {
            'nome': self._extract_name(text),
            'email': self._extract_email(text),
            'telefone': self._extract_phone(text),
            'experiencia': self._extract_experience(text),
            'educacao': self._extract_education(text),
            'habilidades': self._extract_skills(text),
            'senioridade': self._extract_seniority_level(text),
            'areas': self._extract_work_areas(text)
        }
        
        # Cria um resumo narrativo mais inteligente
        summary_parts = []
        
        # Identidade básica
        if info['nome']:
            identity = info['nome']
            if info['senioridade']:
                identity += f" - {info['senioridade']}"
            if info['areas']:
                identity += f" em {', '.join(info['areas'][:2])}"
            summary_parts.append(identity)
        
        # Experiência profissional resumida
        if info['experiencia']:
            exp_summary = self._summarize_experience(info['experiencia'])
            if exp_summary:
                summary_parts.append(f"Experiência: {exp_summary}")
        
        # Formação acadêmica
        if info['educacao']:
            edu_summary = self._summarize_education(info['educacao'])
            if edu_summary:
                summary_parts.append(f"Formação: {edu_summary}")
        
        # Habilidades principais (limitadas às mais importantes)
        if info['habilidades']:
            skills_by_relevance = self._rank_skills_by_importance(info['habilidades'], text)
            if skills_by_relevance:
                summary_parts.append(f"Principais habilidades: {', '.join(skills_by_relevance[:8])}")
        
        # Informações de contato
        contact_info = []
        if info['email']:
            contact_info.append(info['email'])
        if info['telefone']:
            contact_info.append(info['telefone'])
        if contact_info:
            summary_parts.append(f"Contato: {' | '.join(contact_info)}")
        
        return ". ".join(summary_parts) if summary_parts else "Informações não encontradas no currículo."
    
    def _extract_seniority_level(self, text: str) -> str:
        """Identifica nível de senioridade baseado no texto"""
        text_lower = text.lower()
        
        senior_indicators = ['senior', 'sênior', 'líder', 'lead', 'especialista', 'coordenador', 'gerente', 'supervisor']
        junior_indicators = ['junior', 'júnior', 'estagiário', 'trainee', 'aprendiz', 'iniciante']
        mid_indicators = ['pleno', 'analyst', 'analista', 'desenvolvedor', 'designer']
        
        for indicator in senior_indicators:
            if indicator in text_lower:
                return "Profissional Sênior"
        
        for indicator in junior_indicators:
            if indicator in text_lower:
                return "Profissional Júnior"
        
        for indicator in mid_indicators:
            if indicator in text_lower:
                return "Profissional Pleno"
        
        return ""
    
    def _extract_work_areas(self, text: str) -> List[str]:
        """Identifica áreas de atuação profissional"""
        text_lower = text.lower()
        
        areas = {
            'Desenvolvimento de Software': ['desenvolvedor', 'programador', 'software', 'sistemas', 'backend', 'frontend', 'fullstack'],
            'Design': ['designer', 'design', 'ui', 'ux', 'gráfico', 'visual'],
            'Arquitetura': ['arquiteto', 'arquitetura', 'projeto arquitetônico', 'construção', 'edificação'],
            'Engenharia': ['engenheiro', 'engenharia', 'técnico', 'projeto'],
            'Marketing': ['marketing', 'publicidade', 'propaganda', 'comunicação'],
            'Vendas': ['vendas', 'comercial', 'representante', 'consultor de vendas'],
            'Gestão': ['gerente', 'coordenador', 'supervisor', 'líder', 'gestão', 'administração'],
            'Dados': ['dados', 'data', 'analytics', 'business intelligence', 'bi', 'cientista'],
            'Qualidade': ['qualidade', 'qa', 'tester', 'teste']
        }
        
        found_areas = []
        for area, keywords in areas.items():
            for keyword in keywords:
                if keyword in text_lower:
                    found_areas.append(area)
                    break
        
        return found_areas
    
    def _summarize_experience(self, experience_text: str) -> str:
        """Cria resumo da experiência profissional"""
        if not experience_text or len(experience_text) < 20:
            return ""
        
        # Pega as primeiras experiências mais relevantes
        experiences = experience_text.split(';')[:2]  # Máximo 2 experiências
        return '; '.join([exp.strip() for exp in experiences if len(exp.strip()) > 10])
    
    def _summarize_education(self, education_text: str) -> str:
        """Cria resumo da formação acadêmica"""
        if not education_text or len(education_text) < 10:
            return ""
        
        # Prioriza formações superiores
        education_text_lower = education_text.lower()
        if 'mestrado' in education_text_lower or 'master' in education_text_lower:
            return "Mestrado"
        elif 'doutorado' in education_text_lower or 'phd' in education_text_lower:
            return "Doutorado"
        elif 'graduação' in education_text_lower or 'bacharel' in education_text_lower or 'superior' in education_text_lower:
            return "Ensino Superior"
        elif 'técnico' in education_text_lower:
            return "Ensino Técnico"
        
        return education_text.split(';')[0].strip()  # Primeira formação encontrada
    
    def _rank_skills_by_importance(self, skills: List[str], full_text: str) -> List[str]:
        """Ordena habilidades por importância baseada na frequência no texto"""
        if not skills:
            return []
        
        text_lower = full_text.lower()
        skill_counts = []
        
        for skill in skills:
            count = len(re.findall(r'\b' + re.escape(skill.lower()) + r'\b', text_lower))
            skill_counts.append((skill, count))
        
        # Ordena por frequência (descendente) e retorna apenas as habilidades
        sorted_skills = sorted(skill_counts, key=lambda x: x[1], reverse=True)
        return [skill for skill, count in sorted_skills]
    
    def _extract_name(self, text: str) -> Optional[str]:
        patterns = [
            r'Nome[:\s]+([A-ZÁÉÍÓÚÀÂÊÔÃÇ][a-záéíóúàâêôãç]+(?: [A-ZÁÉÍÓÚÀÂÊÔÃÇ][a-záéíóúàâêôãç]+)*)',
            r'^([A-ZÁÉÍÓÚÀÂÊÔÃÇ][a-záéíóúàâêôãç]+(?: [A-ZÁÉÍÓÚÀÂÊÔÃÇ][a-záéíóúàâêôãç]+)+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.MULTILINE)
            if match:
                return match.group(1) if len(match.groups()) > 0 else match.group(0)
        return None
    
    def _extract_email(self, text: str) -> Optional[str]:
        pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        match = re.search(pattern, text)
        return match.group(0) if match else None
    
    def _extract_phone(self, text: str) -> Optional[str]:
        patterns = [
            r'\(?\d{2}\)?[\s\-]?\d{4,5}[\s\-]?\d{4}',
            r'\+55[\s\-]?\(?\d{2}\)?[\s\-]?\d{4,5}[\s\-]?\d{4}'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(0)
        return None
    
    def _extract_experience(self, text: str) -> str:
        """Extrai experiências profissionais de forma mais precisa"""
        lines = text.split('\n')
        experience_lines = []
        in_experience_section = False
        
        # Identifica seções de experiência
        section_indicators = ['experiência profissional', 'experience', 'trabalho', 'histórico profissional']
        
        for line in lines:
            line_clean = line.strip()
            line_lower = line_clean.lower()
            
            # Identifica início da seção de experiência
            if any(indicator in line_lower for indicator in section_indicators):
                in_experience_section = True
                continue
            
            # Para de capturar quando chega em nova seção
            if line_lower.startswith(('formação', 'educação', 'education', 'habilidades', 'skills', 'idiomas', 'languages')):
                in_experience_section = False
                continue
            
            # Captura linhas que parecem ser cargos/empresas
            if in_experience_section and line_clean:
                # Detecta linhas que são títulos de cargo (geralmente com empresa/período)
                if (('-' in line_clean or '|' in line_clean or '(' in line_clean) and 
                    len(line_clean) > 15 and len(line_clean) < 100 and
                    not line_clean.startswith('-') and
                    not line_clean.startswith('•')):
                    experience_lines.append(line_clean)
        
        return '; '.join(experience_lines[:2]) if experience_lines else ""
    
    def _extract_education(self, text: str) -> str:
        """Extrai formação acadêmica de forma mais precisa"""
        lines = text.split('\n')
        education_lines = []
        in_education_section = False
        
        # Identifica seções de formação
        section_indicators = ['formação', 'educação', 'education', 'academic', 'graduação']
        
        for line in lines:
            line_clean = line.strip()
            line_lower = line_clean.lower()
            
            # Identifica início da seção de formação
            if any(indicator in line_lower for indicator in section_indicators):
                in_education_section = True
                continue
            
            # Para de capturar quando chega em nova seção
            if line_lower.startswith(('habilidades', 'skills', 'experiência', 'experience', 'idiomas', 'languages')):
                in_education_section = False
                continue
            
            # Captura linhas que parecem ser cursos/formações
            if in_education_section and line_clean:
                # Detecta linhas que são formações (geralmente com universidade/ano)
                if (('-' in line_clean or '(' in line_clean or any(word in line_lower for word in ['universidade', 'faculdade', 'curso', 'bacharel', 'tecnólogo'])) and 
                    len(line_clean) > 10 and len(line_clean) < 120 and
                    not line_clean.startswith('-') and
                    not line_clean.startswith('•')):
                    education_lines.append(line_clean)
        
        return '; '.join(education_lines[:2]) if education_lines else ""
    
    def _extract_skills(self, text: str) -> List[str]:
        # Expandindo significativamente a lista de habilidades
        skills_categories = {
            'programming': [
                'python', 'java', 'javascript', 'typescript', 'c#', 'c++', 'php', 'ruby', 'go', 'kotlin', 'swift',
                'react', 'angular', 'vue', 'node', 'express', 'django', 'flask', 'fastapi', 'spring', 'laravel'
            ],
            'databases': [
                'sql', 'mysql', 'postgresql', 'mongodb', 'oracle', 'sqlite', 'redis', 'elasticsearch', 'cassandra'
            ],
            'cloud_devops': [
                'docker', 'kubernetes', 'aws', 'azure', 'gcp', 'git', 'jenkins', 'terraform', 'ansible'
            ],
            'design_cad': [
                'sketchup', 'revit', 'autocad', 'solidworks', 'rhino', '3ds max', 'maya', 'blender',
                'photoshop', 'illustrator', 'figma', 'sketch', 'adobe', 'corel', 'indesign'
            ],
            'web_frontend': [
                'html', 'css', 'sass', 'less', 'bootstrap', 'tailwind', 'jquery', 'webpack', 'babel'
            ],
            'mobile': [
                'android', 'ios', 'react native', 'flutter', 'xamarin', 'cordova'
            ],
            'business_tools': [
                'excel', 'powerpoint', 'word', 'sap', 'salesforce', 'jira', 'confluence', 'trello',
                'microsoft office', 'google workspace', 'slack', 'teams'
            ],
            'languages': [
                'inglês', 'espanhol', 'francês', 'alemão', 'italiano', 'chinês', 'japonês',
                'english', 'spanish', 'french', 'german', 'italian', 'chinese', 'japanese'
            ]
        }
        
        found_skills = []
        text_lower = text.lower()
        
        # Busca por todas as categorias de habilidades
        for category, skills in skills_categories.items():
            for skill in skills:
                # Busca por palavra completa para evitar falsos positivos
                if self._find_skill_in_text(skill.lower(), text_lower):
                    found_skills.append(skill.title())
        
        # Remove duplicatas mantendo ordem
        return list(dict.fromkeys(found_skills))
    
    def _find_skill_in_text(self, skill: str, text: str) -> bool:
        """Busca habilidade no texto com maior precisão"""
        import re
        
        # Para habilidades compostas (ex: "3ds max", "react native")
        if ' ' in skill:
            pattern = r'\b' + re.escape(skill) + r'\b'
            return bool(re.search(pattern, text, re.IGNORECASE))
        
        # Para habilidades simples, busca palavra completa
        pattern = r'\b' + re.escape(skill) + r'\b'
        return bool(re.search(pattern, text, re.IGNORECASE))
    
    async def find_best_match(self, curricula: List[Dict[str, Any]], query: str) -> Dict[str, Any]:
        try:
            if not curricula:
                return {
                    'best_matches': [],
                    'justification': 'Nenhum currículo foi fornecido para análise.'
                }
            
            query_embedding = self.sentence_model.encode([query])
            
            curriculum_scores = []
            
            for curriculum in curricula:
                text = curriculum.get('extracted_text', '')
                summary = curriculum.get('summary', '')
                
                combined_text = f"{summary} {text}"
                if len(combined_text.strip()) < 10:
                    curriculum_scores.append({
                        'curriculum': curriculum,
                        'score': 0.0,
                        'relevance': 'Texto insuficiente para análise'
                    })
                    continue
                
                # Calcula múltiplas métricas de relevância
                semantic_score = self._calculate_semantic_similarity(query_embedding, combined_text)
                keyword_score = self._calculate_keyword_match(query, combined_text)
                skill_score = self._calculate_skill_match(query, combined_text)
                
                # Verifica requisitos de tempo de experiência
                experience_penalty = self._calculate_experience_penalty(query, combined_text)
                
                # Score combinado com pesos ajustados
                base_score = (
                    semantic_score * 0.3 +  # Similaridade semântica (reduzida)
                    keyword_score * 0.5 +   # Match de palavras-chave (aumentada) 
                    skill_score * 0.2       # Match de habilidades específicas
                )
                
                # Aplica penalidade por experiência insuficiente
                final_score = base_score * experience_penalty
                
                relevance = self._analyze_relevance_detailed(combined_text, query, keyword_score, skill_score)
                
                curriculum_scores.append({
                    'curriculum': curriculum,
                    'score': float(final_score),
                    'relevance': relevance,
                    'details': {
                        'semantic': round(semantic_score, 3),
                        'keyword': round(keyword_score, 3),
                        'skill': round(skill_score, 3)
                    }
                })
            
            curriculum_scores.sort(key=lambda x: x['score'], reverse=True)
            
            top_matches = curriculum_scores[:3]
            
            justification = self._generate_justification(top_matches, query)
            
            return {
                'best_matches': [
                    {
                        'file_name': match['curriculum']['file_name'],
                        'summary': match['curriculum']['summary'],
                        'score': match['score'],
                        'relevance': match['relevance']
                    }
                    for match in top_matches if match['score'] > 0.1
                ],
                'justification': justification
            }
            
        except Exception as e:
            logger.error(f"Error finding best match: {str(e)}")
            return {
                'best_matches': [],
                'justification': f'Erro na análise: {str(e)}'
            }
    
    def _calculate_semantic_similarity(self, query_embedding, text: str) -> float:
        """Calcula similaridade semântica usando sentence transformers"""
        try:
            if hasattr(self, 'sentence_model') and self.sentence_model:
                text_embedding = self.sentence_model.encode([text])
                similarity = cosine_similarity(query_embedding, text_embedding)[0][0]
                return max(0.0, float(similarity))
            return 0.0
        except Exception as e:
            logger.warning(f"Erro no cálculo de similaridade semântica: {e}")
            return 0.0
    
    def _calculate_keyword_match(self, query: str, text: str) -> float:
        """Calcula match baseado em palavras-chave importantes, priorizando habilidades técnicas"""
        import re
        
        # Expande lista de stopwords para incluir palavras genéricas que não agregam valor
        stopwords = {
            'com', 'para', 'que', 'uma', 'das', 'dos', 'and', 'the', 'for', 'with', 
            'experience', 'experiência', 'anos', 'ano', 'mais', 'menos', 'alguém', 
            'pessoa', 'profissional', 'trabalho', 'cargo', 'função', 'área',
            'conhecimento', 'habilidade', 'competência', 'years', 'year'
        }
        
        # Extrai todas as palavras da query
        all_words = [w.lower() for w in re.findall(r'\b\w{3,}\b', query)]
        
        # Separa palavras técnicas de palavras genéricas
        technical_skills = self._extract_skills(query)
        technical_words = [skill.lower() for skill in technical_skills]
        
        # Filtra palavras importantes (não stopwords)
        important_words = [w for w in all_words if w not in stopwords]
        
        # Se não há palavras importantes, retorna 0
        if not important_words:
            return 0.0
        
        text_lower = text.lower()
        
        # Calcula matches com pesos diferentes
        technical_matches = 0
        other_matches = 0
        technical_count = 0
        other_count = 0
        
        for word in important_words:
            if re.search(r'\b' + re.escape(word) + r'\b', text_lower):
                if word in technical_words:
                    technical_matches += 1
                    technical_count += 1
                else:
                    other_matches += 1
                    other_count += 1
            else:
                if word in technical_words:
                    technical_count += 1
                else:
                    other_count += 1
        
        # Se há habilidades técnicas na query mas nenhuma foi encontrada, penaliza muito
        if technical_count > 0 and technical_matches == 0:
            return 0.0  # Zero score se não encontrar nenhuma habilidade técnica crítica
        
        # Calcula score ponderado: habilidades técnicas têm peso 80%, outras 20%
        technical_score = (technical_matches / technical_count) if technical_count > 0 else 0
        other_score = (other_matches / other_count) if other_count > 0 else 0
        
        if technical_count > 0 and other_count > 0:
            return technical_score * 0.8 + other_score * 0.2
        elif technical_count > 0:
            return technical_score
        else:
            return other_score
    
    def _calculate_skill_match(self, query: str, text: str) -> float:
        """Calcula match específico para habilidades técnicas"""
        # Extrai habilidades da query
        query_skills = self._extract_skills(query)
        text_skills = self._extract_skills(text)
        
        if not query_skills:
            return 0.0
        
        # Calcula intersecção das habilidades
        matched_skills = set(s.lower() for s in query_skills) & set(s.lower() for s in text_skills)
        
        return len(matched_skills) / len(query_skills)
    
    def _calculate_experience_penalty(self, query: str, text: str) -> float:
        """Calcula penalidade baseada em requisitos de tempo de experiência"""
        import re
        
        # Extrai requisitos de anos de experiência da query
        experience_patterns = [
            r'(\d+)\s*\+?\s*anos?\s+de\s+experiência',
            r'mais\s+de\s+(\d+)\s+anos?',
            r'(\d+)\s*\+?\s*years?\s+(?:of\s+)?experience',
            r'more\s+than\s+(\d+)\s+years?',
            r'minimum\s+(\d+)\s+years?',
            r'mínimo\s+(\d+)\s+anos?'
        ]
        
        required_years = 0
        query_lower = query.lower()
        
        for pattern in experience_patterns:
            match = re.search(pattern, query_lower)
            if match:
                required_years = int(match.group(1))
                break
        
        # Se não há requisito específico de tempo, não penaliza
        if required_years == 0:
            return 1.0
        
        # Extrai anos de experiência mencionados no texto
        candidate_years = self._extract_experience_years(text)
        
        # Se não conseguiu extrair anos de experiência, penaliza moderadamente
        if candidate_years == 0:
            return 0.5
        
        # Calcula penalidade baseada na diferença
        if candidate_years >= required_years:
            return 1.0  # Sem penalidade
        elif candidate_years >= required_years * 0.8:
            return 0.8  # Penalidade leve (80% do requisito)
        elif candidate_years >= required_years * 0.6:
            return 0.5  # Penalidade moderada (60% do requisito)
        else:
            return 0.2  # Penalidade alta (menos de 60% do requisito)
    
    def _extract_experience_years(self, text: str) -> int:
        """Extrai anos de experiência do texto do currículo"""
        import re
        from datetime import datetime
        
        # Padrões para extrair anos de experiência
        years_patterns = [
            r'(\d+)\s*anos?\s+de\s+experiência',
            r'experiência\s+de\s+(\d+)\s+anos?',
            r'(\d+)\s*years?\s+(?:of\s+)?experience',
            r'experience\s+(?:of\s+)?(\d+)\s+years?'
        ]
        
        text_lower = text.lower()
        max_years = 0
        
        # Procura por menções diretas de anos de experiência
        for pattern in years_patterns:
            matches = re.findall(pattern, text_lower)
            for match in matches:
                years = int(match)
                max_years = max(max_years, years)
        
        # Se não encontrou menção direta, tenta calcular por datas
        if max_years == 0:
            max_years = self._calculate_years_from_dates(text)
        
        return max_years
    
    def _calculate_years_from_dates(self, text: str) -> int:
        """Calcula anos de experiência baseado em datas mencionadas no texto"""
        import re
        from datetime import datetime
        
        # Padrões de datas
        date_patterns = [
            r'(\d{4})\s*-\s*(\d{4})',          # 2020-2024
            r'(\d{4})\s*-\s*presente',         # 2020-presente
            r'(\d{4})\s*-\s*atual',            # 2020-atual
            r'\((\d{4})-(\d{4})\)',            # (2020-2024)
            r'\((\d{4})-presente\)',           # (2020-presente)
        ]
        
        current_year = datetime.now().year
        total_years = 0
        
        for pattern in date_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                if len(match) == 2:
                    start_year = int(match[0])
                    if match[1].lower() in ['presente', 'atual', 'current']:
                        end_year = current_year
                    else:
                        end_year = int(match[1])
                    
                    if start_year <= end_year:
                        years = end_year - start_year
                        total_years += years
        
        return total_years
    
    def _analyze_relevance_detailed(self, text: str, query: str, keyword_score: float, skill_score: float) -> str:
        """Análise detalhada de relevância"""
        text_lower = text.lower()
        query_lower = query.lower()
        
        # Identifica palavras-chave encontradas
        query_words = [w.lower() for w in re.findall(r'\b\w{3,}\b', query) 
                      if w.lower() not in {'com', 'para', 'que', 'uma', 'das', 'dos', 'and', 'the', 'for', 'with'}]
        
        matched_keywords = []
        for word in query_words:
            if re.search(r'\b' + re.escape(word) + r'\b', text_lower):
                matched_keywords.append(word)
        
        # Identifica habilidades encontradas
        query_skills = self._extract_skills(query)
        text_skills = self._extract_skills(text)
        matched_skills = [s for s in query_skills if s.lower() in [t.lower() for t in text_skills]]
        
        # Monta descrição de relevância
        relevance_parts = []
        
        if matched_skills:
            relevance_parts.append(f"Habilidades encontradas: {', '.join(matched_skills)}")
        
        if matched_keywords:
            relevance_parts.append(f"Palavras-chave: {', '.join(matched_keywords)}")
        
        if keyword_score >= 0.7:
            relevance_parts.append("Alta compatibilidade com critérios")
        elif keyword_score >= 0.4:
            relevance_parts.append("Compatibilidade média com critérios")
        elif keyword_score >= 0.2:
            relevance_parts.append("Baixa compatibilidade com critérios")
        else:
            relevance_parts.append("Critérios não encontrados")
        
        return "; ".join(relevance_parts) if relevance_parts else "Nenhuma relevância identificada"
    
    def _generate_justification(self, matches: List[Dict], query: str) -> str:
        if not matches:
            return "Nenhum currículo adequado encontrado para os critérios especificados."
        
        if matches[0]['score'] < 0.1:
            return "Os currículos analisados apresentam baixa compatibilidade com os requisitos solicitados."
        
        best_match = matches[0]
        justification_parts = []
        
        # Informação sobre o melhor match
        justification_parts.append(
            f"**Melhor Match:** '{best_match['curriculum']['file_name']}' (Score: {best_match['score']:.3f})"
        )
        
        # Detalhes do scoring se disponível
        if 'details' in best_match:
            details = best_match['details']
            justification_parts.append(
                f"Pontuação detalhada - Semântica: {details['semantic']}, "
                f"Palavras-chave: {details['keyword']}, Habilidades: {details['skill']}"
            )
        
        # Razões da escolha
        justification_parts.append(f"Motivos: {best_match['relevance']}")
        
        # Comparação com outros candidatos
        if len(matches) > 1:
            second_best = matches[1]
            score_diff = best_match['score'] - second_best['score']
            
            if score_diff > 0.2:
                justification_parts.append(
                    f"Significativamente superior ao segundo colocado "
                    f"'{second_best['curriculum']['file_name']}' (Score: {second_best['score']:.3f})"
                )
            elif score_diff > 0.05:
                justification_parts.append(
                    f"Ligeiramente superior ao segundo colocado "
                    f"'{second_best['curriculum']['file_name']}' (Score: {second_best['score']:.3f})"
                )
            else:
                justification_parts.append(
                    f"Competição acirrada com '{second_best['curriculum']['file_name']}' "
                    f"(Score: {second_best['score']:.3f}) - Diferença mínima"
                )
        
        # Avaliação geral da qualidade dos matches
        avg_score = sum(m['score'] for m in matches) / len(matches)
        if avg_score >= 0.7:
            justification_parts.append("✅ Excelente qualidade dos candidatos encontrados")
        elif avg_score >= 0.5:
            justification_parts.append("✅ Boa qualidade dos candidatos encontrados")
        elif avg_score >= 0.3:
            justification_parts.append("⚠️ Qualidade moderada dos candidatos")
        else:
            justification_parts.append("⚠️ Baixa compatibilidade geral com os critérios")
        
        return ". ".join(justification_parts)