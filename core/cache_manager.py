"""
Gestionnaire de cache intelligent pour optimiser les performances
"""
import json
import time
import threading
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, asdict
from collections import OrderedDict
import pickle
import hashlib


@dataclass
class CacheEntry:
    """Entrée de cache"""
    key: str
    value: Any
    created_at: datetime
    last_accessed: datetime
    access_count: int
    ttl: Optional[int]  # Time to live en secondes
    size: int  # Taille en bytes
    tags: List[str]


class CacheManager:
    """Gestionnaire de cache intelligent avec LRU et TTL"""
    
    def __init__(self, max_size: int = 1000, max_memory_mb: int = 100):
        self.max_size = max_size
        self.max_memory_bytes = max_memory_mb * 1024 * 1024
        
        # Cache principal (LRU)
        self.cache: OrderedDict[str, CacheEntry] = OrderedDict()
        
        # Index par tags pour invalidation groupée
        self.tag_index: Dict[str, List[str]] = {}
        
        # Statistiques
        self.stats = {
            "hits": 0,
            "misses": 0,
            "evictions": 0,
            "memory_usage": 0
        }
        
        # Thread safety
        self.lock = threading.RLock()
        
        # Nettoyage automatique
        self.cleanup_interval = 300  # 5 minutes
        self.last_cleanup = time.time()
    
    def get(self, key: str) -> Optional[Any]:
        """Récupère une valeur du cache"""
        
        with self.lock:
            # Nettoyage périodique
            self._periodic_cleanup()
            
            if key not in self.cache:
                self.stats["misses"] += 1
                return None
            
            entry = self.cache[key]
            
            # Vérifier TTL
            if self._is_expired(entry):
                self._remove_entry(key)
                self.stats["misses"] += 1
                return None
            
            # Mettre à jour les statistiques d'accès
            entry.last_accessed = datetime.now()
            entry.access_count += 1
            
            # Déplacer en fin (LRU)
            self.cache.move_to_end(key)
            
            self.stats["hits"] += 1
            return entry.value
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None, tags: Optional[List[str]] = None) -> bool:
        """Stocke une valeur dans le cache"""
        
        with self.lock:
            # Calculer la taille
            try:
                serialized = pickle.dumps(value)
                size = len(serialized)
            except Exception:
                # Si on ne peut pas sérialiser, utiliser une estimation
                size = len(str(value))
            
            # Vérifier si on peut stocker
            if size > self.max_memory_bytes:
                return False  # Trop gros pour le cache
            
            # Supprimer l'ancienne entrée si elle existe
            if key in self.cache:
                self._remove_entry(key)
            
            # Créer la nouvelle entrée
            entry = CacheEntry(
                key=key,
                value=value,
                created_at=datetime.now(),
                last_accessed=datetime.now(),
                access_count=1,
                ttl=ttl,
                size=size,
                tags=tags or []
            )
            
            # Faire de la place si nécessaire
            self._make_space(size)
            
            # Ajouter au cache
            self.cache[key] = entry
            self.stats["memory_usage"] += size
            
            # Indexer par tags
            for tag in entry.tags:
                if tag not in self.tag_index:
                    self.tag_index[tag] = []
                self.tag_index[tag].append(key)
            
            return True
    
    def delete(self, key: str) -> bool:
        """Supprime une entrée du cache"""
        
        with self.lock:
            if key in self.cache:
                self._remove_entry(key)
                return True
            return False
    
    def invalidate_by_tag(self, tag: str) -> int:
        """Invalide toutes les entrées avec un tag donné"""
        
        with self.lock:
            if tag not in self.tag_index:
                return 0
            
            keys_to_remove = self.tag_index[tag].copy()
            count = 0
            
            for key in keys_to_remove:
                if key in self.cache:
                    self._remove_entry(key)
                    count += 1
            
            # Nettoyer l'index
            del self.tag_index[tag]
            
            return count
    
    def clear(self):
        """Vide complètement le cache"""
        
        with self.lock:
            self.cache.clear()
            self.tag_index.clear()
            self.stats["memory_usage"] = 0
    
    def get_stats(self) -> Dict[str, Any]:
        """Récupère les statistiques du cache"""
        
        with self.lock:
            total_requests = self.stats["hits"] + self.stats["misses"]
            hit_rate = self.stats["hits"] / total_requests if total_requests > 0 else 0
            
            return {
                "size": len(self.cache),
                "max_size": self.max_size,
                "memory_usage_mb": self.stats["memory_usage"] / (1024 * 1024),
                "max_memory_mb": self.max_memory_bytes / (1024 * 1024),
                "hit_rate": hit_rate,
                "hits": self.stats["hits"],
                "misses": self.stats["misses"],
                "evictions": self.stats["evictions"],
                "tags_count": len(self.tag_index)
            }
    
    def get_hit_rate(self) -> float:
        """Récupère le taux de succès du cache"""
        
        total_requests = self.stats["hits"] + self.stats["misses"]
        return self.stats["hits"] / total_requests if total_requests > 0 else 0
    
    def get_entries_by_pattern(self, pattern: str) -> List[str]:
        """Récupère les clés correspondant à un pattern"""
        
        import re
        with self.lock:
            regex = re.compile(pattern)
            return [key for key in self.cache.keys() if regex.match(key)]
    
    def get_memory_usage(self) -> Dict[str, Any]:
        """Récupère les détails d'utilisation mémoire"""
        
        with self.lock:
            entries_by_size = sorted(
                [(key, entry.size) for key, entry in self.cache.items()],
                key=lambda x: x[1],
                reverse=True
            )
            
            return {
                "total_bytes": self.stats["memory_usage"],
                "total_mb": self.stats["memory_usage"] / (1024 * 1024),
                "entries_count": len(self.cache),
                "avg_entry_size": self.stats["memory_usage"] / len(self.cache) if self.cache else 0,
                "largest_entries": entries_by_size[:10]  # Top 10
            }
    
    def optimize(self):
        """Optimise le cache en supprimant les entrées peu utilisées"""
        
        with self.lock:
            if len(self.cache) < self.max_size * 0.8:
                return  # Pas besoin d'optimiser
            
            # Trier par score d'utilité (accès récent + fréquence)
            now = datetime.now()
            entries_with_score = []
            
            for key, entry in self.cache.items():
                # Score basé sur la fréquence et la récence
                time_since_access = (now - entry.last_accessed).total_seconds()
                recency_score = 1.0 / (1.0 + time_since_access / 3600)  # Décroissance horaire
                frequency_score = min(entry.access_count / 10.0, 1.0)  # Normaliser à 1.0
                
                utility_score = (recency_score + frequency_score) / 2.0
                entries_with_score.append((key, utility_score))
            
            # Trier par score (plus faible = moins utile)
            entries_with_score.sort(key=lambda x: x[1])
            
            # Supprimer les 20% moins utiles
            to_remove = int(len(entries_with_score) * 0.2)
            for key, _ in entries_with_score[:to_remove]:
                self._remove_entry(key)
    
    def _is_expired(self, entry: CacheEntry) -> bool:
        """Vérifie si une entrée a expiré"""
        
        if entry.ttl is None:
            return False
        
        age = (datetime.now() - entry.created_at).total_seconds()
        return age > entry.ttl
    
    def _make_space(self, needed_size: int):
        """Fait de la place dans le cache"""
        
        # Vérifier la limite de taille
        while len(self.cache) >= self.max_size:
            self._evict_lru()
        
        # Vérifier la limite mémoire
        while (self.stats["memory_usage"] + needed_size) > self.max_memory_bytes:
            if not self.cache:
                break
            self._evict_lru()
    
    def _evict_lru(self):
        """Évince l'entrée la moins récemment utilisée"""
        
        if not self.cache:
            return
        
        # Récupérer la première entrée (LRU)
        key = next(iter(self.cache))
        self._remove_entry(key)
        self.stats["evictions"] += 1
    
    def _remove_entry(self, key: str):
        """Supprime une entrée et nettoie les index"""
        
        if key not in self.cache:
            return
        
        entry = self.cache[key]
        
        # Mettre à jour les statistiques
        self.stats["memory_usage"] -= entry.size
        
        # Nettoyer l'index des tags
        for tag in entry.tags:
            if tag in self.tag_index:
                if key in self.tag_index[tag]:
                    self.tag_index[tag].remove(key)
                if not self.tag_index[tag]:
                    del self.tag_index[tag]
        
        # Supprimer du cache
        del self.cache[key]
    
    def _periodic_cleanup(self):
        """Nettoyage périodique des entrées expirées"""
        
        current_time = time.time()
        if current_time - self.last_cleanup < self.cleanup_interval:
            return
        
        self.last_cleanup = current_time
        
        # Supprimer les entrées expirées
        expired_keys = []
        for key, entry in self.cache.items():
            if self._is_expired(entry):
                expired_keys.append(key)
        
        for key in expired_keys:
            self._remove_entry(key)
