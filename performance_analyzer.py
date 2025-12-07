from typing import Dict
import statistics

class PerformanceAnalyzer:
    def analyze(self, results: Dict) -> Dict:
        """Analyze and compare HTTP/2 vs HTTP/3 performance"""
        analysis = {
            'comparison': {},
            'recommendations': [],
            'summary': {}
        }
        
        # Compare each URL
        for url in results['http2'].keys():
            if url in results['http3']:
                comparison = self._compare_protocols(
                    results['http2'][url],
                    results['http3'][url],
                    url
                )
                analysis['comparison'][url] = comparison
        
        # Generate summary
        analysis['summary'] = self._generate_summary(analysis['comparison'])
        
        # Generate recommendations
        analysis['recommendations'] = self._generate_recommendations(analysis['summary'])
        
        return analysis
    
    def _compare_protocols(self, http2_data: Dict, http3_data: Dict, url: str) -> Dict:
        """Compare HTTP/2 and HTTP/3 metrics"""
        comparison = {}
        
        metrics = ['latencies', 'ttfb', 'download_times', 'total_times', 'throughput']
        
        for metric in metrics:
            if metric in http2_data and metric in http3_data:
                h2_mean = http2_data[metric]['mean']
                h3_mean = http3_data[metric]['mean']
                
                if h2_mean > 0:
                    improvement = ((h2_mean - h3_mean) / h2_mean) * 100
                else:
                    improvement = 0
                
                comparison[metric] = {
                    'http2_mean': h2_mean,
                    'http3_mean': h3_mean,
                    'improvement_percent': improvement,
                    'winner': 'HTTP/3' if h3_mean < h2_mean else 'HTTP/2' if metric != 'throughput' else ('HTTP/3' if h3_mean > h2_mean else 'HTTP/2')
                }
        
        return comparison
    
    def _generate_summary(self, comparisons: Dict) -> Dict:
        """Generate overall summary"""
        summary = {
            'http3_wins': 0,
            'http2_wins': 0,
            'average_latency_improvement': [],
            'average_throughput_improvement': []
        }
        
        for url, comparison in comparisons.items():
            for metric, data in comparison.items():
                if data['winner'] == 'HTTP/3':
                    summary['http3_wins'] += 1
                else:
                    summary['http2_wins'] += 1
                
                if metric == 'latencies':
                    summary['average_latency_improvement'].append(data['improvement_percent'])
                elif metric == 'throughput':
                    summary['average_throughput_improvement'].append(data['improvement_percent'])
        
        if summary['average_latency_improvement']:
            summary['avg_latency_improvement'] = statistics.mean(summary['average_latency_improvement'])
        
        if summary['average_throughput_improvement']:
            summary['avg_throughput_improvement'] = statistics.mean(summary['average_throughput_improvement'])
        
        return summary
    
    def _generate_recommendations(self, summary: Dict) -> list:
        """Generate performance recommendations"""
        recommendations = []
        
        if summary.get('avg_latency_improvement', 0) > 10:
            recommendations.append("HTTP/3 shows significant latency improvements (>10%). Consider migrating to HTTP/3.")
        
        if summary.get('avg_throughput_improvement', 0) > 15:
            recommendations.append("HTTP/3 provides better throughput. Ideal for high-bandwidth applications.")
        
        if summary['http3_wins'] > summary['http2_wins']:
            recommendations.append("HTTP/3 outperforms HTTP/2 in most metrics for the tested URLs.")
        else:
            recommendations.append("HTTP/2 performs comparably or better. Evaluate HTTP/3 support on target servers.")
        
        recommendations.append("Monitor QUIC connection stability for production workloads.")
        recommendations.append("Test with varying network conditions (packet loss, jitter) for comprehensive analysis.")
        
        return recommendations