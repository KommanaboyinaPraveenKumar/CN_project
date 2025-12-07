import asyncio
import time
import httpx
from typing import Dict, List
import statistics

class HTTP2Tester:
    def __init__(self, config):
        self.config = config['test_config']
        self.timeout = self.config['timeout']
    
    async def test_url(self, url: str, iterations: int) -> Dict:
        """Test a single URL multiple times and collect metrics"""
        results = {
            'latencies': [],
            'ttfb': [],
            'download_times': [],
            'connection_times': [],
            'total_times': [],
            'throughput': [],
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
                results['status_codes'].append(metrics['status_code'])
                
            except Exception as e:
                results['errors'].append(str(e))
            
            # Small delay between requests
            await asyncio.sleep(0.1)
        
        # Calculate statistics
        return self._calculate_statistics(results)
    
    async def _single_request(self, url: str) -> Dict:
        """Perform a single HTTP/2 request and measure metrics"""
        metrics = {}
        
        async with httpx.AsyncClient(http2=True, timeout=self.timeout) as client:
            # Connection time
            conn_start = time.perf_counter()
            
            # Full request timing
            start_time = time.perf_counter()
            
            response = await client.get(url)
            
            # Time to first byte (approximation)
            ttfb_time = time.perf_counter()
            
            # Read full response
            content = response.content
            end_time = time.perf_counter()
            
            # Calculate metrics
            metrics['total_time'] = (end_time - start_time) * 1000  # ms
            metrics['ttfb'] = (ttfb_time - start_time) * 1000  # ms
            metrics['latency'] = metrics['ttfb']  # Approximation
            metrics['connection_time'] = (conn_start - start_time) * 1000  # ms
            metrics['download_time'] = (end_time - ttfb_time) * 1000  # ms
            metrics['status_code'] = response.status_code
            metrics['content_length'] = len(content)
            
            # Throughput in Mbps
            if metrics['download_time'] > 0:
                metrics['throughput'] = (len(content) * 8) / (metrics['download_time'] / 1000) / 1_000_000
            else:
                metrics['throughput'] = 0
        
        return metrics
    
    def _calculate_statistics(self, results: Dict) -> Dict:
        """Calculate statistical measures from results"""
        stats = {}
        
        for key in ['latencies', 'ttfb', 'download_times', 'connection_times', 'total_times', 'throughput']:
            if results[key]:
                stats[key] = {
                    'mean': statistics.mean(results[key]),
                    'median': statistics.median(results[key]),
                    'min': min(results[key]),
                    'max': max(results[key]),
                    'stdev': statistics.stdev(results[key]) if len(results[key]) > 1 else 0,
                    'p95': self._percentile(results[key], 95),
                    'p99': self._percentile(results[key], 99)
                }
        
        stats['success_rate'] = (len(results['status_codes']) / (len(results['status_codes']) + len(results['errors']))) * 100
        stats['error_count'] = len(results['errors'])
        stats['errors'] = results['errors']
        
        return stats
    
    def _percentile(self, data: List[float], percentile: int) -> float:
        """Calculate percentile value"""
        if not data:
            return 0
        sorted_data = sorted(data)
        index = (percentile / 100) * len(sorted_data)
        if index.is_integer():
            return sorted_data[int(index) - 1]
        else:
            return sorted_data[int(index)]