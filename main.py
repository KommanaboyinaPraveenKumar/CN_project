import asyncio
import yaml
import sys
from datetime import datetime
from http2_tester import HTTP2Tester
from http3_tester import HTTP3Tester
from performance_analyzer import PerformanceAnalyzer
from report_generator import ReportGenerator

class HTTPPerformanceTester:
    def __init__(self, config_path='config.yaml'):
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        self.http2_tester = HTTP2Tester(self.config)
        self.http3_tester = HTTP3Tester(self.config)
        self.analyzer = PerformanceAnalyzer()
        self.reporter = ReportGenerator(self.config['output'])
    
    async def run_tests(self):
        print("=" * 60)
        print("HTTP/2 and HTTP/3 Performance Testing Tool")
        print("=" * 60)
        
        urls = self.config['test_config']['urls']
        iterations = self.config['test_config']['iterations']
        
        results = {
            'http2': {},
            'http3': {},
            'timestamp': datetime.now().isoformat()
        }
        
        # Test HTTP/2
        print("\n[1/2] Testing HTTP/2 Performance...")
        for url in urls:
            print(f"  Testing: {url}")
            results['http2'][url] = await self.http2_tester.test_url(url, iterations)
        
        # Test HTTP/3
        print("\n[2/2] Testing HTTP/3 Performance...")
        for url in urls:
            print(f"  Testing: {url}")
            results['http3'][url] = await self.http3_tester.test_url(url, iterations)
        
        # Analyze results
        print("\n[3/3] Analyzing Results...")
        analysis = self.analyzer.analyze(results)
        
        # Generate reports
        print("\n[4/4] Generating Reports...")
        self.reporter.generate_reports(results, analysis)
        
        print("\n" + "=" * 60)
        print("Testing Complete! Check the results directory.")
        print("=" * 60)
        
        return results, analysis

def main():
    try:
        tester = HTTPPerformanceTester()
        asyncio.run(tester.run_tests())
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user.")
        sys.exit(0)
    except Exception as e:
        import traceback
        print(f"\nError: {e}")
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()