"""
Prompt optimization system for token management and efficiency.
"""

from typing import Dict, List, Any, Optional, Tuple, Union
from dataclasses import dataclass
from enum import Enum
import re
import json
from datetime import datetime

from prompts.base_prompts import PromptTemplate, AgentRole
from prompts.modular_prompts import ModularPromptSystem, PromptModule
from prompts.context_injection import ContextInjector, ContextItem


class OptimizationStrategy(Enum):
    """Strategies for prompt optimization."""
    TOKEN_LIMIT = "token_limit"
    RELEVANCE_BASED = "relevance_based"
    PRIORITY_BASED = "priority_based"
    BALANCED = "balanced"
    PERFORMANCE_FOCUSED = "performance_focused"


class CompressionLevel(Enum):
    """Levels of prompt compression."""
    NONE = 0
    LIGHT = 1
    MODERATE = 2
    AGGRESSIVE = 3


@dataclass
class OptimizationResult:
    """Result of prompt optimization."""
    original_prompt: str
    optimized_prompt: str
    original_tokens: int
    optimized_tokens: int
    compression_ratio: float
    removed_sections: List[str]
    optimization_strategy: OptimizationStrategy
    quality_score: float
    
    def get_savings(self) -> Dict[str, Union[int, float]]:
        """Get optimization savings."""
        return {
            'tokens_saved': self.original_tokens - self.optimized_tokens,
            'percentage_saved': ((self.original_tokens - self.optimized_tokens) / self.original_tokens * 100) if self.original_tokens > 0 else 0,
            'compression_ratio': self.compression_ratio
        }


class PromptOptimizer:
    """System for optimizing prompts for efficiency and effectiveness."""
    
    def __init__(self, modular_system: ModularPromptSystem, context_injector: ContextInjector):
        self.modular_system = modular_system
        self.context_injector = context_injector
        
        # Token estimation parameters
        self.chars_per_token = 4  # Rough estimation
        self.token_overhead = 50  # Buffer for model processing
        
        # Optimization rules
        self.compression_rules = {
            CompressionLevel.LIGHT: {
                'remove_examples': False,
                'truncate_context': False,
                'simplify_language': True,
                'remove_redundancy': True
            },
            CompressionLevel.MODERATE: {
                'remove_examples': True,
                'truncate_context': True,
                'simplify_language': True,
                'remove_redundancy': True,
                'prioritize_sections': True
            },
            CompressionLevel.AGGRESSIVE: {
                'remove_examples': True,
                'truncate_context': True,
                'simplify_language': True,
                'remove_redundancy': True,
                'prioritize_sections': True,
                'use_abbreviations': True,
                'minimal_formatting': True
            }
        }
    
    def optimize_prompt(self, prompt: str, max_tokens: int,
                       strategy: OptimizationStrategy = OptimizationStrategy.BALANCED,
                       preserve_sections: List[str] = None) -> OptimizationResult:
        """Optimize a prompt for token efficiency."""
        
        original_tokens = self.estimate_tokens(prompt)
        
        if original_tokens <= max_tokens:
            return OptimizationResult(
                original_prompt=prompt,
                optimized_prompt=prompt,
                original_tokens=original_tokens,
                optimized_tokens=original_tokens,
                compression_ratio=1.0,
                removed_sections=[],
                optimization_strategy=strategy,
                quality_score=1.0
            )
        
        # Apply optimization strategy
        if strategy == OptimizationStrategy.TOKEN_LIMIT:
            optimized_prompt, removed_sections = self._optimize_by_token_limit(
                prompt, max_tokens, preserve_sections
            )
        elif strategy == OptimizationStrategy.RELEVANCE_BASED:
            optimized_prompt, removed_sections = self._optimize_by_relevance(
                prompt, max_tokens, preserve_sections
            )
        elif strategy == OptimizationStrategy.PRIORITY_BASED:
            optimized_prompt, removed_sections = self._optimize_by_priority(
                prompt, max_tokens, preserve_sections
            )
        elif strategy == OptimizationStrategy.BALANCED:
            optimized_prompt, removed_sections = self._optimize_balanced(
                prompt, max_tokens, preserve_sections
            )
        else:  # PERFORMANCE_FOCUSED
            optimized_prompt, removed_sections = self._optimize_for_performance(
                prompt, max_tokens, preserve_sections
            )
        
        optimized_tokens = self.estimate_tokens(optimized_prompt)
        compression_ratio = optimized_tokens / original_tokens if original_tokens > 0 else 1.0
        quality_score = self._calculate_quality_score(prompt, optimized_prompt, removed_sections)
        
        return OptimizationResult(
            original_prompt=prompt,
            optimized_prompt=optimized_prompt,
            original_tokens=original_tokens,
            optimized_tokens=optimized_tokens,
            compression_ratio=compression_ratio,
            removed_sections=removed_sections,
            optimization_strategy=strategy,
            quality_score=quality_score
        )
    
    def _optimize_by_token_limit(self, prompt: str, max_tokens: int,
                               preserve_sections: List[str] = None) -> Tuple[str, List[str]]:
        """Optimize by strictly adhering to token limits."""
        
        sections = self._split_into_sections(prompt)
        preserve_sections = preserve_sections or []
        removed_sections = []
        
        # Calculate tokens for each section
        section_tokens = {name: self.estimate_tokens(content) for name, content in sections.items()}
        
        # Preserve critical sections first
        preserved_tokens = sum(
            section_tokens[name] for name in preserve_sections 
            if name in section_tokens
        )
        
        available_tokens = max_tokens - preserved_tokens - self.token_overhead
        
        # Sort sections by importance (heuristic)
        section_importance = self._calculate_section_importance(sections)
        sorted_sections = sorted(
            [(name, content) for name, content in sections.items() if name not in preserve_sections],
            key=lambda x: section_importance.get(x[0], 0),
            reverse=True
        )
        
        # Add sections until token limit
        final_sections = {name: sections[name] for name in preserve_sections if name in sections}
        current_tokens = preserved_tokens
        
        for name, content in sorted_sections:
            section_token_cost = section_tokens[name]
            
            if current_tokens + section_token_cost <= available_tokens:
                final_sections[name] = content
                current_tokens += section_token_cost
            else:
                # Try to fit partial content
                remaining_tokens = available_tokens - current_tokens
                if remaining_tokens > 50:  # Minimum useful content
                    truncated_content = self._truncate_content(content, remaining_tokens)
                    final_sections[name] = truncated_content
                    current_tokens += remaining_tokens
                    removed_sections.append(f"{name} (truncated)")
                else:
                    removed_sections.append(name)
        
        optimized_prompt = self._reconstruct_prompt(final_sections)
        return optimized_prompt, removed_sections
    
    def _optimize_by_relevance(self, prompt: str, max_tokens: int,
                             preserve_sections: List[str] = None) -> Tuple[str, List[str]]:
        """Optimize based on content relevance."""
        
        sections = self._split_into_sections(prompt)
        preserve_sections = preserve_sections or []
        removed_sections = []
        
        # Calculate relevance scores
        relevance_scores = self._calculate_relevance_scores(sections)
        
        # Sort by relevance
        sorted_sections = sorted(
            sections.items(),
            key=lambda x: relevance_scores.get(x[0], 0) if x[0] not in preserve_sections else 1.0,
            reverse=True
        )
        
        # Build optimized prompt
        final_sections = {}
        current_tokens = 0
        
        for name, content in sorted_sections:
            section_tokens = self.estimate_tokens(content)
            
            if name in preserve_sections or current_tokens + section_tokens <= max_tokens - self.token_overhead:
                final_sections[name] = content
                current_tokens += section_tokens
            else:
                removed_sections.append(name)
        
        optimized_prompt = self._reconstruct_prompt(final_sections)
        return optimized_prompt, removed_sections
    
    def _optimize_by_priority(self, prompt: str, max_tokens: int,
                            preserve_sections: List[str] = None) -> Tuple[str, List[str]]:
        """Optimize based on section priorities."""
        
        sections = self._split_into_sections(prompt)
        preserve_sections = preserve_sections or []
        removed_sections = []
        
        # Define section priorities
        section_priorities = {
            'header': 10,
            'role': 10,
            'task': 9,
            'context': 8,
            'requirements': 8,
            'constraints': 7,
            'examples': 5,
            'output_format': 6,
            'footer': 3
        }
        
        # Sort by priority
        sorted_sections = sorted(
            sections.items(),
            key=lambda x: section_priorities.get(x[0].lower(), 5),
            reverse=True
        )
        
        # Build optimized prompt
        final_sections = {}
        current_tokens = 0
        
        for name, content in sorted_sections:
            section_tokens = self.estimate_tokens(content)
            
            if name in preserve_sections or current_tokens + section_tokens <= max_tokens - self.token_overhead:
                final_sections[name] = content
                current_tokens += section_tokens
            else:
                removed_sections.append(name)
        
        optimized_prompt = self._reconstruct_prompt(final_sections)
        return optimized_prompt, removed_sections
    
    def _optimize_balanced(self, prompt: str, max_tokens: int,
                         preserve_sections: List[str] = None) -> Tuple[str, List[str]]:
        """Optimize using a balanced approach."""
        
        sections = self._split_into_sections(prompt)
        preserve_sections = preserve_sections or []
        removed_sections = []
        
        # Calculate combined scores (relevance + priority + importance)
        relevance_scores = self._calculate_relevance_scores(sections)
        importance_scores = self._calculate_section_importance(sections)
        
        section_priorities = {
            'header': 10, 'role': 10, 'task': 9, 'context': 8,
            'requirements': 8, 'constraints': 7, 'examples': 5,
            'output_format': 6, 'footer': 3
        }
        
        combined_scores = {}
        for name in sections:
            relevance = relevance_scores.get(name, 0.5)
            importance = importance_scores.get(name, 0.5)
            priority = section_priorities.get(name.lower(), 5) / 10.0
            
            combined_scores[name] = (relevance * 0.4 + importance * 0.3 + priority * 0.3)
        
        # Sort by combined score
        sorted_sections = sorted(
            sections.items(),
            key=lambda x: combined_scores.get(x[0], 0) if x[0] not in preserve_sections else 1.0,
            reverse=True
        )
        
        # Build optimized prompt with smart truncation
        final_sections = {}
        current_tokens = 0
        
        for name, content in sorted_sections:
            section_tokens = self.estimate_tokens(content)
            
            if name in preserve_sections:
                final_sections[name] = content
                current_tokens += section_tokens
            elif current_tokens + section_tokens <= max_tokens - self.token_overhead:
                final_sections[name] = content
                current_tokens += section_tokens
            else:
                # Try smart truncation for important sections
                if combined_scores.get(name, 0) > 0.6:
                    remaining_tokens = max_tokens - self.token_overhead - current_tokens
                    if remaining_tokens > 100:  # Minimum useful content
                        truncated_content = self._smart_truncate(content, remaining_tokens)
                        final_sections[name] = truncated_content
                        current_tokens += remaining_tokens
                        removed_sections.append(f"{name} (truncated)")
                        break
                
                removed_sections.append(name)
        
        optimized_prompt = self._reconstruct_prompt(final_sections)
        return optimized_prompt, removed_sections
    
    def _optimize_for_performance(self, prompt: str, max_tokens: int,
                                preserve_sections: List[str] = None) -> Tuple[str, List[str]]:
        """Optimize for model performance and response quality."""
        
        # Apply aggressive compression techniques
        compressed_prompt = self._apply_compression(prompt, CompressionLevel.MODERATE)
        
        # Then apply balanced optimization
        return self._optimize_balanced(compressed_prompt, max_tokens, preserve_sections)
    
    def _apply_compression(self, prompt: str, level: CompressionLevel) -> str:
        """Apply compression techniques to reduce prompt size."""
        
        if level == CompressionLevel.NONE:
            return prompt
        
        rules = self.compression_rules[level]
        compressed = prompt
        
        if rules.get('remove_redundancy'):
            compressed = self._remove_redundancy(compressed)
        
        if rules.get('simplify_language'):
            compressed = self._simplify_language(compressed)
        
        if rules.get('remove_examples') and 'EXAMPLES:' in compressed:
            compressed = re.sub(r'EXAMPLES:.*?(?=\n[A-Z]+:|$)', '', compressed, flags=re.DOTALL)
        
        if rules.get('use_abbreviations'):
            compressed = self._apply_abbreviations(compressed)
        
        if rules.get('minimal_formatting'):
            compressed = self._minimize_formatting(compressed)
        
        return compressed.strip()
    
    def _remove_redundancy(self, text: str) -> str:
        """Remove redundant information from text."""
        
        # Remove duplicate lines
        lines = text.split('\n')
        seen_lines = set()
        unique_lines = []
        
        for line in lines:
            line_clean = line.strip().lower()
            if line_clean and line_clean not in seen_lines:
                seen_lines.add(line_clean)
                unique_lines.append(line)
            elif not line_clean:  # Keep empty lines for formatting
                unique_lines.append(line)
        
        # Remove repetitive phrases
        text = '\n'.join(unique_lines)
        
        # Common redundant phrases
        redundant_patterns = [
            r'\b(please )?make sure to\b',
            r'\bensure that you\b',
            r'\bit is important to\b',
            r'\byou should\b',
            r'\bremember to\b'
        ]
        
        for pattern in redundant_patterns:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE)
        
        return text
    
    def _simplify_language(self, text: str) -> str:
        """Simplify language to reduce token count."""
        
        # Replace verbose phrases with concise alternatives
        replacements = {
            r'\bin order to\b': 'to',
            r'\bdue to the fact that\b': 'because',
            r'\bfor the purpose of\b': 'to',
            r'\bat this point in time\b': 'now',
            r'\bin the event that\b': 'if',
            r'\bwith regard to\b': 'regarding',
            r'\btake into consideration\b': 'consider',
            r'\bmake a decision\b': 'decide',
            r'\bcome to a conclusion\b': 'conclude',
            r'\bperform an analysis\b': 'analyze'
        }
        
        for pattern, replacement in replacements.items():
            text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
        
        return text
    
    def _apply_abbreviations(self, text: str) -> str:
        """Apply common abbreviations to reduce token count."""
        
        abbreviations = {
            r'\bapplication\b': 'app',
            r'\bdatabase\b': 'DB',
            r'\bapplication programming interface\b': 'API',
            r'\buser interface\b': 'UI',
            r'\buser experience\b': 'UX',
            r'\bconfiguration\b': 'config',
            r'\bdocumentation\b': 'docs',
            r'\brepository\b': 'repo',
            r'\benvironment\b': 'env',
            r'\bparameter\b': 'param',
            r'\bvariable\b': 'var',
            r'\bfunction\b': 'func',
            r'\bmethod\b': 'method',
            r'\bclass\b': 'class'
        }
        
        for pattern, abbrev in abbreviations.items():
            text = re.sub(pattern, abbrev, text, flags=re.IGNORECASE)
        
        return text
    
    def _minimize_formatting(self, text: str) -> str:
        """Minimize formatting to reduce tokens."""
        
        # Remove excessive whitespace
        text = re.sub(r'\n\s*\n\s*\n', '\n\n', text)  # Max 2 consecutive newlines
        text = re.sub(r' +', ' ', text)  # Multiple spaces to single space
        
        # Simplify bullet points
        text = re.sub(r'^[\s]*[-*•]\s*', '- ', text, flags=re.MULTILINE)
        
        # Remove decorative elements
        text = re.sub(r'[=]{3,}', '---', text)
        text = re.sub(r'[*]{3,}', '***', text)
        
        return text.strip()
    
    def _split_into_sections(self, prompt: str) -> Dict[str, str]:
        """Split prompt into logical sections."""
        
        sections = {}
        current_section = "header"
        current_content = []
        
        lines = prompt.split('\n')
        
        for line in lines:
            # Check if line is a section header
            if re.match(r'^[A-Z][A-Z\s]+:$', line.strip()) or \
               re.match(r'^#{1,3}\s+[A-Z]', line.strip()):
                
                # Save previous section
                if current_content:
                    sections[current_section] = '\n'.join(current_content).strip()
                
                # Start new section
                current_section = line.strip().lower().replace(':', '').replace('#', '').strip()
                current_content = [line]
            else:
                current_content.append(line)
        
        # Save last section
        if current_content:
            sections[current_section] = '\n'.join(current_content).strip()
        
        return sections
    
    def _calculate_section_importance(self, sections: Dict[str, str]) -> Dict[str, float]:
        """Calculate importance scores for sections."""
        
        importance_scores = {}
        
        for name, content in sections.items():
            score = 0.5  # Base score
            
            # Length-based importance
            content_length = len(content)
            if content_length > 500:
                score += 0.2
            elif content_length > 200:
                score += 0.1
            
            # Keyword-based importance
            important_keywords = [
                'task', 'requirement', 'objective', 'goal', 'critical',
                'must', 'should', 'need', 'important', 'essential'
            ]
            
            keyword_count = sum(1 for keyword in important_keywords 
                              if keyword in content.lower())
            score += min(keyword_count * 0.1, 0.3)
            
            # Section name importance
            name_lower = name.lower()
            if any(key in name_lower for key in ['task', 'requirement', 'objective']):
                score += 0.2
            elif any(key in name_lower for key in ['context', 'background']):
                score += 0.1
            elif any(key in name_lower for key in ['example', 'sample']):
                score -= 0.1
            
            importance_scores[name] = min(score, 1.0)
        
        return importance_scores
    
    def _calculate_relevance_scores(self, sections: Dict[str, str]) -> Dict[str, float]:
        """Calculate relevance scores for sections."""
        
        relevance_scores = {}
        
        # This is a simplified relevance calculation
        # In a real implementation, this could use more sophisticated NLP techniques
        
        for name, content in sections.items():
            score = 0.5  # Base score
            
            # Check for action words
            action_words = [
                'generate', 'create', 'build', 'develop', 'implement',
                'analyze', 'review', 'test', 'optimize', 'design'
            ]
            
            action_count = sum(1 for word in action_words 
                             if word in content.lower())
            score += min(action_count * 0.1, 0.3)
            
            # Check for specific technical terms
            tech_terms = [
                'code', 'function', 'class', 'method', 'api', 'database',
                'algorithm', 'architecture', 'framework', 'library'
            ]
            
            tech_count = sum(1 for term in tech_terms 
                           if term in content.lower())
            score += min(tech_count * 0.05, 0.2)
            
            relevance_scores[name] = min(score, 1.0)
        
        return relevance_scores
    
    def _truncate_content(self, content: str, max_tokens: int) -> str:
        """Truncate content to fit within token limits."""
        
        max_chars = max_tokens * self.chars_per_token
        
        if len(content) <= max_chars:
            return content
        
        # Try to truncate at sentence boundaries
        sentences = content.split('. ')
        truncated = ""
        
        for sentence in sentences:
            if len(truncated + sentence + '. ') <= max_chars - 3:  # Leave space for "..."
                truncated += sentence + '. ' if truncated else sentence + '. '
            else:
                break
        
        if not truncated:
            # Fallback to word boundaries
            words = content.split()
            truncated = ""
            
            for word in words:
                if len(truncated + ' ' + word) <= max_chars - 3:
                    truncated += ' ' + word if truncated else word
                else:
                    break
        
        return (truncated.strip() + "...") if truncated else content[:max_chars-3] + "..."
    
    def _smart_truncate(self, content: str, max_tokens: int) -> str:
        """Smart truncation that preserves important information."""
        
        # Split into paragraphs
        paragraphs = content.split('\n\n')
        
        # Score paragraphs by importance
        paragraph_scores = []
        for i, paragraph in enumerate(paragraphs):
            score = self._score_paragraph_importance(paragraph)
            paragraph_scores.append((score, i, paragraph))
        
        # Sort by importance
        paragraph_scores.sort(reverse=True)
        
        # Add paragraphs until token limit
        selected_paragraphs = []
        current_tokens = 0
        
        for score, original_index, paragraph in paragraph_scores:
            paragraph_tokens = self.estimate_tokens(paragraph)
            
            if current_tokens + paragraph_tokens <= max_tokens:
                selected_paragraphs.append((original_index, paragraph))
                current_tokens += paragraph_tokens
        
        # Sort by original order
        selected_paragraphs.sort(key=lambda x: x[0])
        
        # Reconstruct content
        result = '\n\n'.join([para for _, para in selected_paragraphs])
        
        if current_tokens < max_tokens and len(paragraph_scores) > len(selected_paragraphs):
            result += "\n\n[Content truncated for brevity...]"
        
        return result
    
    def _score_paragraph_importance(self, paragraph: str) -> float:
        """Score a paragraph's importance."""
        
        score = 0.5  # Base score
        
        # Length factor
        if len(paragraph) > 200:
            score += 0.1
        
        # Important keywords
        important_words = [
            'important', 'critical', 'must', 'required', 'essential',
            'key', 'main', 'primary', 'core', 'fundamental'
        ]
        
        for word in important_words:
            if word in paragraph.lower():
                score += 0.1
        
        # Technical content
        tech_indicators = [
            'function', 'method', 'class', 'variable', 'parameter',
            'return', 'implement', 'algorithm', 'data structure'
        ]
        
        tech_count = sum(1 for indicator in tech_indicators 
                        if indicator in paragraph.lower())
        score += min(tech_count * 0.05, 0.2)
        
        return min(score, 1.0)
    
    def _reconstruct_prompt(self, sections: Dict[str, str]) -> str:
        """Reconstruct prompt from sections."""
        
        # Define preferred section order
        section_order = [
            'header', 'role', 'context', 'task', 'requirements',
            'constraints', 'examples', 'output_format', 'footer'
        ]
        
        ordered_sections = []
        
        # Add sections in preferred order
        for section_name in section_order:
            if section_name in sections:
                ordered_sections.append(sections[section_name])
        
        # Add any remaining sections
        for section_name, content in sections.items():
            if section_name not in section_order:
                ordered_sections.append(content)
        
        return '\n\n'.join(ordered_sections)
    
    def _calculate_quality_score(self, original: str, optimized: str, 
                               removed_sections: List[str]) -> float:
        """Calculate quality score for optimization."""
        
        # Base score
        score = 1.0
        
        # Penalize for removed content
        penalty_per_section = 0.1
        score -= len(removed_sections) * penalty_per_section
        
        # Penalize for aggressive compression
        compression_ratio = len(optimized) / len(original) if len(original) > 0 else 1.0
        if compression_ratio < 0.5:
            score -= 0.2
        elif compression_ratio < 0.7:
            score -= 0.1
        
        # Bonus for preserving important sections
        important_sections = ['task', 'requirements', 'context']
        preserved_important = sum(1 for section in important_sections 
                                if section not in [s.split(' ')[0] for s in removed_sections])
        score += preserved_important * 0.05
        
        return max(0.0, min(1.0, score))
    
    def estimate_tokens(self, text: str) -> int:
        """Estimate token count for text."""
        
        if not text:
            return 0
        
        # Basic estimation based on character count
        base_tokens = len(text) // self.chars_per_token
        
        # Adjust for special tokens and formatting
        special_chars = text.count('\n') + text.count('\t')
        formatting_tokens = special_chars // 2
        
        return base_tokens + formatting_tokens
    
    def batch_optimize(self, prompts: List[str], max_tokens: int,
                      strategy: OptimizationStrategy = OptimizationStrategy.BALANCED) -> List[OptimizationResult]:
        """Optimize multiple prompts in batch."""
        
        results = []
        
        for prompt in prompts:
            result = self.optimize_prompt(prompt, max_tokens, strategy)
            results.append(result)
        
        return results
    
    def get_optimization_stats(self, results: List[OptimizationResult]) -> Dict[str, Any]:
        """Get statistics from optimization results."""
        
        if not results:
            return {}
        
        total_original_tokens = sum(r.original_tokens for r in results)
        total_optimized_tokens = sum(r.optimized_tokens for r in results)
        
        stats = {
            'total_prompts': len(results),
            'total_tokens_saved': total_original_tokens - total_optimized_tokens,
            'average_compression_ratio': sum(r.compression_ratio for r in results) / len(results),
            'average_quality_score': sum(r.quality_score for r in results) / len(results),
            'strategies_used': {},
            'most_removed_sections': {}
        }
        
        # Count strategies
        for result in results:
            strategy = result.optimization_strategy.value
            stats['strategies_used'][strategy] = stats['strategies_used'].get(strategy, 0) + 1
        
        # Count removed sections
        for result in results:
            for section in result.removed_sections:
                section_name = section.split(' ')[0]  # Remove "(truncated)" suffix
                stats['most_removed_sections'][section_name] = \
                    stats['most_removed_sections'].get(section_name, 0) + 1
        
        return stats
