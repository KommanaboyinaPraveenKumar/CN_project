import json
import os
from datetime import datetime
import matplotlib.pyplot as plt
import pandas as pd
from typing import Dict

class ReportGenerator:
    def __init__(self, output_config):
        self.config = output_config
        self.output_dir = output_config['directory']
        os.makedirs(self.output_dir, exist_ok=True)
    
    def generate_reports(self, results: Dict, analysis: Dict):
        """Generate all configured report formats"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if 'json' in self.config['format']:
            self._generate_json_report(results, analysis, timestamp)
        
        if 'csv' in self.config['format']:
            self._generate_csv_report(results, timestamp)
        
        if 'html' in self.config['format']:
            self._generate_html_report(results, analysis, timestamp)
        
        if self.config.get('generate_graphs', False):
            self._generate_graphs(results, analysis, timestamp)
    
    def _generate_json_report(self, results: Dict, analysis: Dict, timestamp: str):
        """Generate JSON report"""
        report = {
            'results': results,
            'analysis': analysis,
            'timestamp': timestamp
        }
        
        filepath = os.path.join(self.output_dir, f'report_{timestamp}.json')
        with open(filepath, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"  ✓ JSON report saved: {filepath}")
    
    def _generate_csv_report(self, results: Dict, timestamp: str):
        """Generate CSV report"""
        data = []
        
        for protocol in ['http2', 'http3']:
            for url, metrics in results[protocol].items():
                for metric_name, metric_data in metrics.items():
                    if isinstance(metric_data, dict) and 'mean' in metric_data:
                        data.append({
                            'protocol': protocol.upper(),
                            'url': url,
                            'metric': metric_name,
                            'mean': metric_data['mean'],
                            'median': metric_data['median'],
                            'min': metric_data['min'],
                            'max': metric_data['max'],
                            'stdev': metric_data['stdev'],
                            'p95': metric_data['p95'],
                            'p99': metric_data['p99']
                        })
        
        df = pd.DataFrame(data)
        filepath = os.path.join(self.output_dir, f'report_{timestamp}.csv')
        df.to_csv(filepath, index=False)
        
        print(f"  ✓ CSV report saved: {filepath}")
    
    def _generate_html_report(self, results: Dict, analysis: Dict, timestamp: str):
        """Generate HTML report"""
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>HTTP/2 vs HTTP/3 Performance Report</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; background: #f5f5f5; }}
                .container {{ max-width: 1200px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; }}
                h1 {{ color: #333; border-bottom: 3px solid #4CAF50; padding-bottom: 10px; }}
                h2 {{ color: #555; margin-top: 30px; }}
                table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
                th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }}
                th {{ background-color: #4CAF50; color: white; }}
                tr:hover {{ background-color: #f5f5f5; }}
                .metric {{ font-weight: bold; color: #4CAF50; }}
                .winner {{ background-color: #d4edda; }}
                .recommendation {{ background: #e7f3ff; padding: 15px; margin: 10px 0; border-left: 4px solid #2196F3; }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>HTTP/2 vs HTTP/3 Performance Analysis Report</h1>
                <p><strong>Generated:</strong> {timestamp}</p>
                
                <h2>Summary</h2>
                <p><strong>HTTP/3 Wins:</strong> {analysis['summary'].get('http3_wins', 0)}</p>
                <p><strong>HTTP/2 Wins:</strong> {analysis['summary'].get('http2_wins', 0)}</p>
                <p><strong>Average Latency Improvement:</strong> {analysis['summary'].get('avg_latency_improvement', 0):.2f}%</p>
                
                <h2>Recommendations</h2>
        """
        
        for rec in analysis['recommendations']:
            html_content += f'<div class="recommendation">• {rec}</div>'
        
        html_content += """
            </div>
        </body>
        </html>
        """
        
        filepath = os.path.join(self.output_dir, f'report_{timestamp}.html')
        with open(filepath, 'w') as f:
            f.write(html_content)
        
        print(f"  ✓ HTML report saved: {filepath}")
    
    def _generate_graphs(self, results: Dict, analysis: Dict, timestamp: str):
        """Generate performance comparison graphs"""
        # Latency comparison
        fig, axes = plt.subplots(2, 2, figsize=(15, 10))
        fig.suptitle('HTTP/2 vs HTTP/3 Performance Comparison', fontsize=16)
        
        # Extract data for plotting
        urls = list(results['http2'].keys())
        
        # Latency
        h2_latencies = [results['http2'][url]['latencies']['mean'] for url in urls]
        h3_latencies = [results['http3'][url]['latencies']['mean'] for url in urls]
        
        axes[0, 0].bar(range(len(urls)), h2_latencies, alpha=0.7, label='HTTP/2')
        axes[0, 0].bar(range(len(urls)), h3_latencies, alpha=0.7, label='HTTP/3')
        axes[0, 0].set_title('Average Latency (ms)')
        axes[0, 0].set_xlabel('URLs')
        axes[0, 0].set_ylabel('Latency (ms)')
        axes[0, 0].legend()
        
        # Throughput
        h2_throughput = [results['http2'][url]['throughput']['mean'] for url in urls]
        h3_throughput = [results['http3'][url]['throughput']['mean'] for url in urls]
        
        axes[0, 1].bar(range(len(urls)), h2_throughput, alpha=0.7, label='HTTP/2')
        axes[0, 1].bar(range(len(urls)), h3_throughput, alpha=0.7, label='HTTP/3')
        axes[0, 1].set_title('Average Throughput (Mbps)')
        axes[0, 1].set_xlabel('URLs')
        axes[0, 1].set_ylabel('Throughput (Mbps)')
        axes[0, 1].legend()
        
        # TTFB
        h2_ttfb = [results['http2'][url]['ttfb']['mean'] for url in urls]
        h3_ttfb = [results['http3'][url]['ttfb']['mean'] for url in urls]
        
        axes[1, 0].bar(range(len(urls)), h2_ttfb, alpha=0.7, label='HTTP/2')
        axes[1, 0].bar(range(len(urls)), h3_ttfb, alpha=0.7, label='HTTP/3')
        axes[1, 0].set_title('Time to First Byte (ms)')
        axes[1, 0].set_xlabel('URLs')
        axes[1, 0].set_ylabel('TTFB (ms)')
        axes[1, 0].legend()
        
        # Success Rate
        h2_success = [results['http2'][url]['success_rate'] for url in urls]
        h3_success = [results['http3'][url]['success_rate'] for url in urls]
        
        axes[1, 1].bar(range(len(urls)), h2_success, alpha=0.7, label='HTTP/2')
        axes[1, 1].bar(range(len(urls)), h3_success, alpha=0.7, label='HTTP/3')
        axes[1, 1].set_title('Success Rate (%)')
        axes[1, 1].set_xlabel('URLs')
        axes[1, 1].set_ylabel('Success Rate (%)')
        axes[1, 1].legend()
        
        plt.tight_layout()
        
        filepath = os.path.join(self.output_dir, f'performance_graphs_{timestamp}.png')
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"  ✓ Performance graphs saved: {filepath}")