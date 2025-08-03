"""
API Client for Multi-Agent System
Handles external API integrations and HTTP requests
"""

import requests
import json
import time
from typing import Dict, List, Optional, Any, Union, Callable
from dataclasses import dataclass, asdict
from enum import Enum
import logging
from urllib.parse import urljoin
import asyncio
import aiohttp
from datetime import datetime, timedelta
import hashlib

logger = logging.getLogger(__name__)

class HTTPMethod(Enum):
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    DELETE = "DELETE"
    PATCH = "PATCH"
    HEAD = "HEAD"
    OPTIONS = "OPTIONS"

@dataclass
class APIEndpoint:
    """Represents an API endpoint configuration"""
    name: str
    url: str
    method: HTTPMethod
    headers: Optional[Dict[str, str]] = None
    auth_required: bool = False
    rate_limit: int = 100  # requests per minute
    timeout: int = 30
    retry_count: int = 3
    retry_delay: float = 1.0
    cache_ttl: int = 300  # seconds
    
    def __post_init__(self):
        if self.headers is None:
            self.headers = {}

@dataclass
class APIResponse:
    """Represents an API response"""
    status_code: int
    data: Any
    headers: Dict[str, str]
    url: str
    method: str
    duration: float
    cached: bool = False
    error: Optional[str] = None

@dataclass
class RateLimitInfo:
    """Rate limiting information"""
    requests_made: int
    window_start: datetime
    window_duration: int  # minutes
    limit: int

class APIClient:
    """Generic API client with advanced features"""
    
    def __init__(self, base_url: str = "", default_headers: Optional[Dict[str, str]] = None,
                 auth_token: Optional[str] = None, rate_limit_global: int = 1000):
        self.base_url = base_url.rstrip('/')
        self.default_headers = default_headers or {}
        self.auth_token = auth_token
        self.rate_limit_global = rate_limit_global
        
        self.endpoints: Dict[str, APIEndpoint] = {}
        self.rate_limits: Dict[str, RateLimitInfo] = {}
        self.response_cache: Dict[str, tuple] = {}
        self.session = requests.Session()
        
        self.session.headers.update({
            'User-Agent': 'Multi-Agent-System/1.0',
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        })
        
        if self.default_headers:
            self.session.headers.update(self.default_headers)
        
        if self.auth_token:
            self.session.headers['Authorization'] = f'Bearer {self.auth_token}'
    
    def register_endpoint(self, endpoint: APIEndpoint):
        self.endpoints[endpoint.name] = endpoint
        logger.info(f"Registered endpoint: {endpoint.name}")
    
    def register_endpoints_from_config(self, config: Dict[str, Any]):
        for name, endpoint_config in config.items():
            endpoint = APIEndpoint(
                name=name,
                url=endpoint_config['url'],
                method=HTTPMethod(endpoint_config.get('method', 'GET')),
                headers=endpoint_config.get('headers', {}),
                auth_required=endpoint_config.get('auth_required', False),
                rate_limit=endpoint_config.get('rate_limit', 100),
                timeout=endpoint_config.get('timeout', 30),
                retry_count=endpoint_config.get('retry_count', 3),
                retry_delay=endpoint_config.get('retry_delay', 1.0),
                cache_ttl=endpoint_config.get('cache_ttl', 300)
            )
            self.register_endpoint(endpoint)
    
    def _check_rate_limit(self, endpoint_name: str, endpoint: APIEndpoint) -> bool:
        now = datetime.now()
        
        if endpoint_name in self.rate_limits:
            rate_info = self.rate_limits[endpoint_name]
            if now - rate_info.window_start > timedelta(minutes=rate_info.window_duration):
                rate_info.requests_made = 0
                rate_info.window_start = now
            if rate_info.requests_made >= rate_info.limit:
                logger.warning(f"Rate limit exceeded for endpoint: {endpoint_name}")
                return False
        else:
            self.rate_limits[endpoint_name] = RateLimitInfo(
                requests_made=0, window_start=now, window_duration=1, limit=endpoint.rate_limit
            )
        
        return True
    
    def _update_rate_limit(self, endpoint_name: str):
        if endpoint_name in self.rate_limits:
            self.rate_limits[endpoint_name].requests_made += 1
    
    def _get_cache_key(self, url: str, method: str, params: Optional[Dict[str, Any]] = None, data: Any = None) -> str:
        key_data = f"{method}:{url}"
        if params:
            key_data += f":params:{json.dumps(params, sort_keys=True)}"
        if data:
            key_data += f":data:{json.dumps(data, sort_keys=True) if isinstance(data, dict) else str(data)}"
        
        return hashlib.md5(key_data.encode()).hexdigest()
    
    def _get_cached_response(self, cache_key: str, ttl: int) -> Optional[APIResponse]:
        if cache_key in self.response_cache:
            response, timestamp = self.response_cache[cache_key]
            if time.time() - timestamp < ttl:
                response.cached = True
                return response
            else:
                del self.response_cache[cache_key]
        return None
    
    def _cache_response(self, cache_key: str, response: APIResponse):
        self.response_cache[cache_key] = (response, time.time())
    
    def _make_request(self, endpoint: APIEndpoint, params: Optional[Dict[str, Any]] = None, 
                     data: Any = None, files: Optional[Dict[str, Any]] = None, **kwargs) -> APIResponse:
        
        url = urljoin(self.base_url + '/', endpoint.url.lstrip('/'))
        
        cache_key = None
        if endpoint.method == HTTPMethod.GET and endpoint.cache_ttl > 0:
            cache_key = self._get_cache_key(url, endpoint.method.value, params, data)
            cached_response = self._get_cached_response(cache_key, endpoint.cache_ttl)
            if cached_response:
                logger.debug(f"Returning cached response for {endpoint.name}")
                return cached_response
        
        if not self._check_rate_limit(endpoint.name, endpoint):
            return APIResponse(status_code=429, data=None, headers={}, url=url, method=endpoint.method.value, duration=0, error="Rate limit exceeded")
        
        # CORRECTION : Créer une copie standard des headers de session pour éviter les problèmes de type.
        headers = dict(self.session.headers)
        if endpoint.headers:
            headers.update(endpoint.headers)
        
        request_kwargs: Dict[str, Any] = {'timeout': endpoint.timeout, 'params': params, 'headers': headers}
        
        if endpoint.method in [HTTPMethod.POST, HTTPMethod.PUT, HTTPMethod.PATCH]:
            if files:
                request_kwargs['files'] = files
                if 'Content-Type' in headers: del headers['Content-Type']
            elif data:
                request_kwargs['json' if isinstance(data, dict) else 'data'] = data
        
        request_kwargs.update(kwargs)
        
        last_error = None
        start_time = time.time()
        
        for attempt in range(endpoint.retry_count + 1):
            try:
                response = self.session.request(endpoint.method.value, url, **request_kwargs)
                duration = time.time() - start_time
                self._update_rate_limit(endpoint.name)
                
                response_data: Any = None
                try:
                    if response.headers.get('content-type', '').startswith('application/json'):
                        response_data = response.json()
                    else:
                        response_data = response.text
                except Exception:
                    response_data = response.content
                
                api_response = APIResponse(
                    status_code=response.status_code, data=response_data, headers=dict(response.headers),
                    url=url, method=endpoint.method.value, duration=duration,
                    error=None if response.ok else f"HTTP {response.status_code}"
                )
                
                if response.ok and cache_key and endpoint.method == HTTPMethod.GET and endpoint.cache_ttl > 0:
                    self._cache_response(cache_key, api_response)
                
                return api_response
                
            except requests.exceptions.RequestException as e:
                last_error = str(e)
                logger.warning(f"Request attempt {attempt + 1} failed for {endpoint.name}: {e}")
                if attempt < endpoint.retry_count:
                    time.sleep(endpoint.retry_delay * (2 ** attempt))
        
        return APIResponse(
            status_code=0, data=None, headers={}, url=url, method=endpoint.method.value,
            duration=time.time() - start_time,
            error=f"Request failed after {endpoint.retry_count + 1} attempts: {last_error}"
        )
    
    def call_endpoint(self, endpoint_name: str, params: Optional[Dict[str, Any]] = None, 
                     data: Any = None, files: Optional[Dict[str, Any]] = None, **kwargs) -> APIResponse:
        if endpoint_name not in self.endpoints:
            return APIResponse(status_code=400, data=None, headers={}, url="", method="", duration=0, error=f"Endpoint '{endpoint_name}' not registered")
        
        endpoint = self.endpoints[endpoint_name]
        return self._make_request(endpoint, params, data, files, **kwargs)
    
    def get(self, url: str, params: Optional[Dict[str, Any]] = None, **kwargs) -> APIResponse:
        endpoint = APIEndpoint(name="temp_get", url=url, method=HTTPMethod.GET)
        return self._make_request(endpoint, params=params, **kwargs)
    
    def post(self, url: str, data: Any = None, files: Optional[Dict[str, Any]] = None, **kwargs) -> APIResponse:
        endpoint = APIEndpoint(name="temp_post", url=url, method=HTTPMethod.POST)
        return self._make_request(endpoint, data=data, files=files, **kwargs)
    
    def put(self, url: str, data: Any = None, **kwargs) -> APIResponse:
        endpoint = APIEndpoint(name="temp_put", url=url, method=HTTPMethod.PUT)
        return self._make_request(endpoint, data=data, **kwargs)
    
    def delete(self, url: str, **kwargs) -> APIResponse:
        endpoint = APIEndpoint(name="temp_delete", url=url, method=HTTPMethod.DELETE)
        return self._make_request(endpoint, **kwargs)
    
    def patch(self, url: str, data: Any = None, **kwargs) -> APIResponse:
        endpoint = APIEndpoint(name="temp_patch", url=url, method=HTTPMethod.PATCH)
        return self._make_request(endpoint, data=data, **kwargs)
    
    async def async_call_endpoint(self, endpoint_name: str, params: Optional[Dict[str, Any]] = None, 
                                 data: Any = None, **kwargs) -> APIResponse:
        if endpoint_name not in self.endpoints:
            return APIResponse(status_code=400, data=None, headers={}, url="", method="", duration=0, error=f"Endpoint '{endpoint_name}' not registered")
        
        endpoint = self.endpoints[endpoint_name]
        url = urljoin(self.base_url + '/', endpoint.url.lstrip('/'))
        
        if not self._check_rate_limit(endpoint_name, endpoint):
            return APIResponse(status_code=429, data=None, headers={}, url=url, method=endpoint.method.value, duration=0, error="Rate limit exceeded")
        
        start_time = time.time()
        
        try:
            async with aiohttp.ClientSession() as session:
                # CORRECTION : Créer une copie standard des headers et mettre à jour si nécessaire.
                headers = dict(self.session.headers)
                if endpoint.headers:
                    headers.update(endpoint.headers)
                
                request_kwargs: Dict[str, Any] = {'timeout': aiohttp.ClientTimeout(total=endpoint.timeout), 'params': params, 'headers': headers}
                
                if endpoint.method in [HTTPMethod.POST, HTTPMethod.PUT, HTTPMethod.PATCH] and data:
                    request_kwargs['json' if isinstance(data, dict) else 'data'] = data
                
                async with session.request(endpoint.method.value, url, **request_kwargs) as response:
                    duration = time.time() - start_time
                    self._update_rate_limit(endpoint_name)
                    
                    response_data: Any = None
                    try:
                        if response.headers.get('content-type', '').startswith('application/json'):
                            response_data = await response.json()
                        else:
                            response_data = await response.text()
                    except Exception:
                        response_data = await response.read()
                    
                    return APIResponse(
                        status_code=response.status, data=response_data, headers=dict(response.headers),
                        url=str(response.url), method=endpoint.method.value, duration=duration,
                        error=None if response.ok else f"HTTP {response.status}"
                    )
        
        except Exception as e:
            return APIResponse(
                status_code=0, data=None, headers={}, url=url, method=endpoint.method.value,
                duration=time.time() - start_time, error=str(e)
            )
    
    def batch_call(self, calls: List[Dict[str, Any]]) -> List[APIResponse]:
        responses: List[APIResponse] = []
        
        for call in calls:
            endpoint_name = call.get('endpoint')
            # CORRECTION : Gestion plus robuste des appels invalides.
            if not isinstance(endpoint_name, str):
                logger.warning(f"Invalid batch call item, missing or invalid 'endpoint': {call}")
                responses.append(APIResponse(status_code=400, data=None, headers={}, url="", method="", duration=0, error="Invalid batch call: 'endpoint' key missing or not a string."))
                continue
            
            params = call.get('params')
            data = call.get('data')
            files = call.get('files')
            
            response = self.call_endpoint(endpoint_name, params, data, files)
            responses.append(response)
        
        return responses
    
    async def async_batch_call(self, calls: List[Dict[str, Any]]) -> List[APIResponse]:
        tasks = []
        
        for call in calls:
            endpoint_name = call.get('endpoint')
            # CORRECTION : Gestion plus robuste des appels invalides pour l'asynchrone.
            if not isinstance(endpoint_name, str):
                logger.warning(f"Invalid async batch call item, missing or invalid 'endpoint': {call}")
                async def error_coro() -> APIResponse:
                    return APIResponse(status_code=400, data=None, headers={}, url="", method="", duration=0, error="Invalid batch call: 'endpoint' key missing or not a string.")
                tasks.append(error_coro())
                continue

            params = call.get('params')
            data = call.get('data')
            
            task = self.async_call_endpoint(endpoint_name, params, data)
            tasks.append(task)
        
        return await asyncio.gather(*tasks)
    
    def set_auth_token(self, token: str, token_type: str = "Bearer"):
        self.auth_token = token
        self.session.headers['Authorization'] = f'{token_type} {token}'
    
    def set_api_key(self, api_key: str, header_name: str = "X-API-Key"):
        self.session.headers[header_name] = api_key
    
    def clear_cache(self):
        self.response_cache.clear()
        logger.info("Response cache cleared")
    
    def get_cache_stats(self) -> Dict[str, Any]:
        total_entries = len(self.response_cache)
        current_time = time.time()
        
        valid_entries = sum(1 for _, (_, timestamp) in self.response_cache.items() if current_time - timestamp < 300)
        expired_entries = total_entries - valid_entries
        
        return {
            "total_entries": total_entries,
            "valid_entries": valid_entries,
            "expired_entries": expired_entries,
            "cache_hit_ratio": valid_entries / max(total_entries, 1)
        }
    
    def get_rate_limit_status(self) -> Dict[str, Dict[str, Any]]:
        status = {}
        current_time = datetime.now()
        
        for endpoint_name, rate_info in self.rate_limits.items():
            window_elapsed = (current_time - rate_info.window_start).total_seconds() / 60
            status[endpoint_name] = {
                "requests_made": rate_info.requests_made,
                "limit": rate_info.limit,
                "window_elapsed_minutes": window_elapsed,
                "requests_remaining": max(0, rate_info.limit - rate_info.requests_made),
                "reset_time": rate_info.window_start + timedelta(minutes=rate_info.window_duration)
            }
        
        return status
    
    def export_endpoints_config(self) -> Dict[str, Any]:
        config = {}
        for name, endpoint in self.endpoints.items():
            data = asdict(endpoint)
            data['method'] = endpoint.method.value
            config[name] = data
        return config
    
    def get_client_stats(self) -> Dict[str, Any]:
        return {
            "base_url": self.base_url,
            "registered_endpoints": len(self.endpoints),
            "rate_limit_status": self.get_rate_limit_status(),
            "cache_stats": self.get_cache_stats(),
            "session_headers": dict(self.session.headers)
        }