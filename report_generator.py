import json
import os
from datetime import datetime
import matplotlib.pyplot as plt
import pandas as pd
from typing import Dict
import seaborn as sns


class ReportGenerator:
    def __init__(self, output_config):
        self.config = output_config
        self.output_dir = output_config['directory']
        os.makedirs(self.output_dir, exist_ok=True)
    
    def generate_reports(self, results: Dict, analysis: Dict):
        """Generate all configured report formats"""
        if 'json' in self.config['format']:
            self._generate_json_report(results, analysis)
        
        if 'csv' in self.config['format']:
            self._generate_csv_report(results)
        
        if 'html' in self.config['format']:
            self._generate_html_report(results, analysis)
        
        if self.config.get('generate_graphs', False):
            self._generate_graphs(results, analysis)
    
    def _generate_json_report(self, results: Dict, analysis: Dict):
        """Generate JSON report"""
        report = {
            'results': results,
            'analysis': analysis,
            'timestamp': datetime.now().isoformat()
        }
        
        filepath = os.path.join(self.output_dir, 'report.json')
        with open(filepath, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"  [OK] JSON report saved: {filepath}")
    
    def _generate_csv_report(self, results: Dict):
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
                            'mean': metric_data.get('mean', 0),
                            'median': metric_data.get('median', 0),
                            'min': metric_data.get('min', 0),
                            'max': metric_data.get('max', 0),
                            'stdev': metric_data.get('stdev', 0),
                            'p95': metric_data.get('p95', 0),
                            'p99': metric_data.get('p99', 0)
                        })
                    elif isinstance(metric_data, (int, float)):
                        # Handle simple numeric metrics like success_rate
                        data.append({
                            'protocol': protocol.upper(),
                            'url': url,
                            'metric': metric_name,
                            'mean': metric_data,
                            'median': 0,
                            'min': 0,
                            'max': 0,
                            'stdev': 0,
                            'p95': 0,
                            'p99': 0
                        })
        
        df = pd.DataFrame(data)
        filepath = os.path.join(self.output_dir, 'report.csv')
        df.to_csv(filepath, index=False)
        
        print(f"  [OK] CSV report saved: {filepath}")
    
    def _generate_html_report(self, results: Dict, analysis: Dict):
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
                <p><strong>Generated:</strong> {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</p>
                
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
        
        filepath = os.path.join(self.output_dir, 'report.html')
        with open(filepath, 'w') as f:
            f.write(html_content)
        
        print(f"  [OK] HTML report saved: {filepath}")
    
    def _generate_graphs(self, results: Dict, analysis: Dict):
        """Generate performance comparison graphs (notebook-style visualizations)."""
        sns.set(style="whitegrid")

        # 1. Convert nested results dict -> long-form DataFrame
        rows = []
        for proto_key in ["http2", "http3"]:
            protocol_label = "HTTP/2" if proto_key == "http2" else "HTTP/3"
            for url, metrics in results[proto_key].items():
                # metrics like: {"latencies": {...}, "throughput": {...}, "ttfb": {...}, "success_rate": float}
                for metric_name, metric_value in metrics.items():
                    if isinstance(metric_value, dict) and 'mean' in metric_value:
                        # metrics with stats dict: {"mean": ..., "median": ..., ...}
                        rows.append({
                            "protocol": protocol_label,
                            "url": url,
                            "metric": metric_name,
                            "mean": metric_value.get("mean", None)
                        })
                    elif isinstance(metric_value, (int, float)):
                        # success_rate or other simple numeric metrics
                        rows.append({
                            "protocol": protocol_label,
                            "url": url,
                            "metric": metric_name,
                            "mean": metric_value
                        })

        df = pd.DataFrame(rows)

        # Helper to plot a single metric
        def plot_metric(metric_name: str, title: str, ylabel: str, filename_suffix: str):
            plot_df = df[df["metric"] == metric_name]
            if plot_df.empty:
                return None  # nothing to plot for this metric

            plt.figure(figsize=(10, 6))
            sns.barplot(data=plot_df, x="url", y="mean", hue="protocol")
            plt.title(title)
            plt.xlabel("URL")
            plt.ylabel(ylabel)
            plt.xticks(rotation=45, ha="right")
            plt.tight_layout()

            out_path = os.path.join(
                self.output_dir,
                f"{filename_suffix}.png"
            )
            plt.savefig(out_path, dpi=300, bbox_inches="tight")
            plt.close()
            return out_path

        saved_files = []

        # 2. Latency (ms)
        path = plot_metric(
            metric_name="latencies",
            title="Average Latency (HTTP/2 vs HTTP/3)",
            ylabel="Latency (ms)",
            filename_suffix="latency_comparison"
        )
        if path:
            saved_files.append(path)

        # 3. Throughput (your units, e.g. bytes/s or Mbps)
        path = plot_metric(
            metric_name="throughput",
            title="Average Throughput (HTTP/2 vs HTTP/3)",
            ylabel="Throughput",
            filename_suffix="throughput_comparison"
        )
        if path:
            saved_files.append(path)

        # 4. TTFB (ms)
        path = plot_metric(
            metric_name="ttfb",
            title="Time To First Byte (TTFB) (HTTP/2 vs HTTP/3)",
            ylabel="TTFB (ms)",
            filename_suffix="ttfb_comparison"
        )
        if path:
            saved_files.append(path)

        # 5. Success rate (%)
        path = plot_metric(
            metric_name="success_rate",
            title="Success Rate (HTTP/2 vs HTTP/3)",
            ylabel="Success Rate (%)",
            filename_suffix="success_rate_comparison"
        )
        if path:
            saved_files.append(path)

        if saved_files:
            print("  [OK] Performance graphs saved:")
            for p in saved_files:
                print(f"    - {p}")
        else:
            print("  [WARN] No graphs generated (no matching data).")
