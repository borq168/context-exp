"""
文本处理工具
"""
import re
import jieba
from typing import Dict, Any, List, Optional, Set
from loguru import logger


class TextProcessor:
    """文本处理工具类"""
    
    def __init__(self):
        self.stop_words = self._load_stop_words()
    
    def _load_stop_words(self) -> Set[str]:
        """加载停用词表"""
        # 简化的停用词表
        stop_words = {
            '的', '了', '在', '是', '我', '有', '和', '就', '不', '人', '都', '一', '一个',
            '上', '也', '很', '到', '说', '要', '去', '你', '会', '着', '没有', '看', '好',
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of',
            'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have',
            'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should'
        }
        return stop_words
    
    def clean_text(self, text: str, options: Optional[Dict[str, Any]] = None) -> str:
        """清理文本"""
        if not text:
            return ""
        
        options = options or {}
        
        # 去除HTML标签
        if options.get("remove_html", True):
            text = re.sub(r'<[^>]+>', '', text)
        
        # 去除URL
        if options.get("remove_urls", True):
            text = re.sub(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', '', text)
        
        # 去除邮箱
        if options.get("remove_emails", True):
            text = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', '', text)
        
        # 去除多余空白字符
        if options.get("normalize_whitespace", True):
            text = re.sub(r'\s+', ' ', text)
        
        # 去除特殊字符
        if options.get("remove_special_chars", False):
            text = re.sub(r'[^\w\s\u4e00-\u9fff]', '', text)
        
        # 转换大小写
        case_option = options.get("case")
        if case_option == "lower":
            text = text.lower()
        elif case_option == "upper":
            text = text.upper()
        elif case_option == "title":
            text = text.title()
        
        return text.strip()
    
    def tokenize(self, text: str, language: str = "auto") -> List[str]:
        """分词"""
        if not text:
            return []
        
        # 检测语言
        if language == "auto":
            language = self._detect_language(text)
        
        if language == "chinese":
            # 中文分词
            tokens = list(jieba.cut(text))
        else:
            # 英文分词（简单空格分割）
            tokens = text.split()
        
        # 过滤空字符串
        tokens = [token.strip() for token in tokens if token.strip()]
        
        return tokens
    
    def remove_stop_words(self, tokens: List[str]) -> List[str]:
        """去除停用词"""
        return [token for token in tokens if token.lower() not in self.stop_words]
    
    def extract_keywords(
        self, 
        text: str, 
        top_k: int = 10, 
        min_length: int = 2
    ) -> List[Dict[str, Any]]:
        """提取关键词"""
        # 清理文本
        cleaned_text = self.clean_text(text)
        
        # 分词
        tokens = self.tokenize(cleaned_text)
        
        # 去除停用词
        tokens = self.remove_stop_words(tokens)
        
        # 过滤长度
        tokens = [token for token in tokens if len(token) >= min_length]
        
        # 统计词频
        word_freq = {}
        for token in tokens:
            word_freq[token] = word_freq.get(token, 0) + 1
        
        # 排序并返回前k个
        sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
        
        keywords = []
        for word, freq in sorted_words[:top_k]:
            keywords.append({
                "word": word,
                "frequency": freq,
                "weight": freq / len(tokens) if tokens else 0
            })
        
        return keywords
    
    def extract_sentences(self, text: str) -> List[str]:
        """提取句子"""
        if not text:
            return []
        
        # 中英文句子分割
        sentences = re.split(r'[。！？.!?]+', text)
        
        # 清理和过滤
        sentences = [sent.strip() for sent in sentences if sent.strip()]
        
        return sentences
    
    def extract_patterns(self, text: str, patterns: Dict[str, str]) -> Dict[str, List[str]]:
        """根据正则模式提取内容"""
        results = {}
        
        for pattern_name, pattern_regex in patterns.items():
            try:
                matches = re.findall(pattern_regex, text, re.IGNORECASE)
                results[pattern_name] = matches
            except re.error as e:
                logger.warning(f"正则表达式错误 {pattern_name}: {e}")
                results[pattern_name] = []
        
        return results
    
    def calculate_similarity(self, text1: str, text2: str, method: str = "jaccard") -> float:
        """计算文本相似度"""
        if not text1 or not text2:
            return 0.0
        
        if method == "jaccard":
            return self._jaccard_similarity(text1, text2)
        elif method == "cosine":
            return self._cosine_similarity(text1, text2)
        else:
            raise ValueError(f"不支持的相似度计算方法: {method}")
    
    def summarize_text(
        self, 
        text: str, 
        max_sentences: int = 3,
        method: str = "frequency"
    ) -> str:
        """文本摘要"""
        sentences = self.extract_sentences(text)
        
        if len(sentences) <= max_sentences:
            return text
        
        if method == "frequency":
            return self._frequency_based_summary(sentences, max_sentences)
        elif method == "position":
            return self._position_based_summary(sentences, max_sentences)
        else:
            raise ValueError(f"不支持的摘要方法: {method}")
    
    def analyze_sentiment(self, text: str) -> Dict[str, Any]:
        """情感分析（简化版）"""
        # 简化的情感词典
        positive_words = {
            '好', '棒', '优秀', '满意', '喜欢', '赞', '完美', '出色', '杰出',
            'good', 'great', 'excellent', 'amazing', 'wonderful', 'perfect', 'outstanding'
        }
        
        negative_words = {
            '坏', '差', '糟糕', '失望', '讨厌', '垃圾', '恶心', '糟糕', '可怕',
            'bad', 'terrible', 'awful', 'horrible', 'disgusting', 'disappointing', 'hate'
        }
        
        # 分词
        tokens = self.tokenize(text.lower())
        
        # 统计情感词
        positive_count = sum(1 for token in tokens if token in positive_words)
        negative_count = sum(1 for token in tokens if token in negative_words)
        
        # 计算情感分数
        total_sentiment = positive_count - negative_count
        
        if total_sentiment > 0:
            sentiment = "positive"
        elif total_sentiment < 0:
            sentiment = "negative"
        else:
            sentiment = "neutral"
        
        return {
            "sentiment": sentiment,
            "confidence": abs(total_sentiment) / len(tokens) if tokens else 0,
            "positive_words": positive_count,
            "negative_words": negative_count,
            "sentiment_score": total_sentiment
        }
    
    def extract_entities(self, text: str, entity_types: List[str]) -> Dict[str, List[str]]:
        """简单实体提取"""
        entities = {}
        
        for entity_type in entity_types:
            if entity_type == "phone":
                pattern = r'\b(?:\+?86[-\s]?)?\d{3}[-\s]?\d{4}[-\s]?\d{4}\b|\b\d{11}\b'
                entities[entity_type] = re.findall(pattern, text)
            
            elif entity_type == "email":
                pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
                entities[entity_type] = re.findall(pattern, text)
            
            elif entity_type == "date":
                pattern = r'\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?|\d{1,2}[-/]\d{1,2}[-/]\d{4}'
                entities[entity_type] = re.findall(pattern, text)
            
            elif entity_type == "money":
                pattern = r'[\$￥€£¥]\s*[\d,]+\.?\d*|[\d,]+\.?\d*\s*[元美元欧元英镑日元]'
                entities[entity_type] = re.findall(pattern, text)
            
            elif entity_type == "id_card":
                pattern = r'\b\d{17}[\dX]\b|\b\d{15}\b'
                entities[entity_type] = re.findall(pattern, text)
            
            else:
                entities[entity_type] = []
        
        return entities
    
    def _detect_language(self, text: str) -> str:
        """简单语言检测"""
        chinese_char_count = len(re.findall(r'[\u4e00-\u9fff]', text))
        total_chars = len(text)
        
        if chinese_char_count / total_chars > 0.3:
            return "chinese"
        else:
            return "english"
    
    def _jaccard_similarity(self, text1: str, text2: str) -> float:
        """Jaccard相似度"""
        tokens1 = set(self.tokenize(text1.lower()))
        tokens2 = set(self.tokenize(text2.lower()))
        
        intersection = tokens1.intersection(tokens2)
        union = tokens1.union(tokens2)
        
        return len(intersection) / len(union) if union else 0.0
    
    def _cosine_similarity(self, text1: str, text2: str) -> float:
        """余弦相似度（简化版）"""
        tokens1 = self.tokenize(text1.lower())
        tokens2 = self.tokenize(text2.lower())
        
        # 构建词汇表
        vocab = set(tokens1 + tokens2)
        
        # 构建向量
        vec1 = [tokens1.count(word) for word in vocab]
        vec2 = [tokens2.count(word) for word in vocab]
        
        # 计算余弦相似度
        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        magnitude1 = sum(a ** 2 for a in vec1) ** 0.5
        magnitude2 = sum(b ** 2 for b in vec2) ** 0.5
        
        if magnitude1 == 0 or magnitude2 == 0:
            return 0.0
        
        return dot_product / (magnitude1 * magnitude2)
    
    def _frequency_based_summary(self, sentences: List[str], max_sentences: int) -> str:
        """基于词频的摘要"""
        # 计算每个句子的重要性分数
        sentence_scores = {}
        
        # 提取所有词语
        all_words = []
        for sentence in sentences:
            words = self.tokenize(sentence.lower())
            words = self.remove_stop_words(words)
            all_words.extend(words)
        
        # 计算词频
        word_freq = {}
        for word in all_words:
            word_freq[word] = word_freq.get(word, 0) + 1
        
        # 计算句子分数
        for i, sentence in enumerate(sentences):
            words = self.tokenize(sentence.lower())
            words = self.remove_stop_words(words)
            
            score = 0
            for word in words:
                score += word_freq.get(word, 0)
            
            sentence_scores[i] = score / len(words) if words else 0
        
        # 选择分数最高的句子
        top_sentences = sorted(sentence_scores.items(), key=lambda x: x[1], reverse=True)[:max_sentences]
        top_sentences.sort(key=lambda x: x[0])  # 按原始顺序排序
        
        return '。'.join([sentences[i] for i, _ in top_sentences])
    
    def _position_based_summary(self, sentences: List[str], max_sentences: int) -> str:
        """基于位置的摘要"""
        # 选择开头、中间和结尾的句子
        total = len(sentences)
        
        if max_sentences >= total:
            return '。'.join(sentences)
        
        selected_indices = []
        
        # 开头句子
        selected_indices.append(0)
        
        # 中间句子
        if max_sentences > 2 and total > 2:
            mid_count = max_sentences - 2
            for i in range(mid_count):
                idx = (total // (mid_count + 1)) * (i + 1)
                if idx not in selected_indices and idx < total:
                    selected_indices.append(idx)
        
        # 结尾句子
        if max_sentences > 1 and total > 1:
            selected_indices.append(total - 1)
        
        # 去重并排序
        selected_indices = sorted(list(set(selected_indices)))
        
        return '。'.join([sentences[i] for i in selected_indices])
    
    def get_text_statistics(self, text: str) -> Dict[str, Any]:
        """获取文本统计信息"""
        if not text:
            return {}
        
        # 基础统计
        char_count = len(text)
        word_count = len(self.tokenize(text))
        sentence_count = len(self.extract_sentences(text))
        paragraph_count = len([p for p in text.split('\n') if p.strip()])
        
        # 语言检测
        language = self._detect_language(text)
        
        # 复杂度分析
        avg_words_per_sentence = word_count / sentence_count if sentence_count > 0 else 0
        avg_chars_per_word = char_count / word_count if word_count > 0 else 0
        
        return {
            "character_count": char_count,
            "word_count": word_count,
            "sentence_count": sentence_count,
            "paragraph_count": paragraph_count,
            "language": language,
            "average_words_per_sentence": round(avg_words_per_sentence, 2),
            "average_characters_per_word": round(avg_chars_per_word, 2),
            "readability": "simple" if avg_words_per_sentence < 15 else "complex"
        }