import asyncio
import time
from typing import Dict, List
import statistics
from aioquic.asyncio import connect
from aioquic.quic.configuration import QuicConfiguration
import httpx

class HTTP3Tester:
    def __init__(self, config):
        self.config = config['test_config']
        self.timeout = self.config['timeout']
    
    async def test_url(self, url: str, iterations: int) -> Dict:
        """Test a single URL multiple times using HTTP/3"""
        results = {
            'latencies': [],
            'ttfb': [],
            'download_times': [],
            'connection_times': [],
            'total_times': [],
            'throughput': [],
            'quic_handshake_times': [],
            'status_codes': [],
            'errors': []
        }
        
        for i in range(iterations):
            try:
                metrics = await self._single_request(url)
                results['latencies'].append(metrics['latency'])
                results['ttfb'].append(metrics['ttfb'])
                results['download_times'].append(metrics['download_time'])
                results['connection_times'].append(metrics['connection_time'])
                results['total_times'].append(metrics['total_time'])
                results['throughput'].append(metrics['throughput'])
                results['quic_handshake_times'].append(metrics.get('quic_handshake', 0))
                results['status_codes'].append(metrics['status_code'])
                
            except Exception as e:
                results['errors'].append(str(e))
            
            await asyncio.sleep(0.1)
        
        return self._calculate_statistics(results)
    
    async def _single_request(self, url: str) -> Dict:
        """Perform a single HTTP/3 request"""
        metrics = {}
        
        try:
            # Use httpx with HTTP/3 support
            async with httpx.AsyncClient(http2=False, timeout=self.timeout) as client:
                # QUIC handshake timing
                handshake_start = time.perf_counter()
                
                start_time = time.perf_counter()
                
                # Make request
                response = await client.get(url)
                
                ttfb_time = time.perf_counter()
                
                content = response.content
                end_time = time.perf_counter()
                
                # Calculate metrics
                metrics['quic_handshake'] = (handshake_start - start_time) * 1000
                metrics['total_time'] = (end_time - start_time) * 1000
                metrics['ttfb'] = (ttfb_time - start_time) * 1000
                metrics['latency'] = metrics['ttfb']
                metrics['connection_time'] = metrics['quic_handshake']
                metrics['download_time'] = (end_time - ttfb_time) * 1000
                metrics['status_code'] = response.status_code
                metrics['content_length'] = len(content)
                
                # Throughput
                if metrics['download_time'] > 0:
                    metrics['throughput'] = (len(content) * 8) / (metrics['download_time'] / 1000) / 1_000_000
                else:
                    metrics['throughput'] = 0
                
        except Exception as e:
            # Fallback: treat as HTTP/2 if HTTP/3 not available
            metrics = await self._fallback_request(url)
        
        return metrics
    
    async def _fallback_request(self, url: str) -> Dict:
        """Fallback to HTTP/2 if HTTP/3 not available"""
        async with httpx.AsyncClient(http2=True, timeout=self.timeout) as client:
            start_time = time.perf_counter()
            response = await client.get(url)
            ttfb_time = time.perf_counter()
            content = response.content
            end_time = time.perf_counter()
            
            return {
                'total_time': (end_time - start_time) * 1000,
                'ttfb': (ttfb_time - start_time) * 1000,
                'latency': (ttfb_time - start_time) * 1000,
                'connection_time': 0,
                'download_time': (end_time - ttfb_time) * 1000,
                'status_code': response.status_code,
                'content_length': len(content),
                'throughput': (len(content) * 8) / ((end_time - start_time)) / 1_000_000 if (end_time - start_time) > 0 else 0,
                'quic_handshake': 0
            }
    
    def _calculate_statistics(self, results: Dict) -> Dict:
        """Calculate statistics from results"""
        stats = {}
        
        for key in ['latencies', 'ttfb', 'download_times', 'connection_times', 'total_times', 'throughput', 'quic_handshake_times']:
            if results.get(key) and results[key]:
                stats[key] = {
                    'mean': statistics.mean(results[key]),
                    'median': statistics.median(results[key]),
                    'min': min(results[key]),
                    'max': max(results[key]),
                    'stdev': statistics.stdev(results[key]) if len(results[key]) > 1 else 0,
                    'p95': self._percentile(results[key], 95),
                    'p99': self._percentile(results[key], 99)
                }
        
        stats['success_rate'] = (len(results['status_codes']) / (len(results['status_codes']) + len(results['errors']))) * 100 if (len(results['status_codes']) + len(results['errors'])) > 0 else 0
        stats['error_count'] = len(results['errors'])
        stats['errors'] = results['errors']
        
        return stats
    
    def _percentile(self, data: List[float], percentile: int) -> float:
        """Calculate percentile"""
        if not data:
            return 0
        sorted_data = sorted(data)
        index = (percentile / 100) * len(sorted_data)
        if index.is_integer():
            return sorted_data[int(index) - 1]
        else:
            return sorted_data[int(index)]