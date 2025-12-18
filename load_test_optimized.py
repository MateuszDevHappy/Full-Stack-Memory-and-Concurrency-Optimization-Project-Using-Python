#!/usr/bin/env python3
"""
Enhanced load testing script for the OPTIMIZED Memory & Concurrency Test Dashboard
This script will make 10,000 requests to test the optimized version
"""

import asyncio
import aiohttp
import time
import json
import random
import psutil
from typing import List, Dict, Any

class OptimizedLoadTester:
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.results = []
        self.errors = []
        self.start_time = None
        self.end_time = None
        self.cpu_samples = []
        
    async def make_request(self, session: aiohttp.ClientSession, request_id: int) -> Dict[str, Any]:
        """Make a single API request"""
        n = random.randint(40, 49)  # Random Fibonacci input
        
        try:
            async with session.post(
                f"{self.base_url}/api/compute",
                json={"n": n},
                timeout=aiohttp.ClientTimeout(total=60)  # Increased timeout for CPU-intensive work
            ) as response:
                data = await response.json()
                return {
                    "request_id": request_id,
                    "status": "success",
                    "status_code": response.status,
                    "data": data,
                    "timestamp": time.time()
                }
        except Exception as e:
            return {
                "request_id": request_id,
                "status": "error",
                "error": str(e),
                "timestamp": time.time()
            }
    
    async def monitor_cpu(self, duration: float):
        """Monitor CPU usage during the test"""
        start_time = time.time()
        while time.time() - start_time < duration:
            cpu_percent = psutil.cpu_percent(interval=0.1)
            self.cpu_samples.append(cpu_percent)
            await asyncio.sleep(0.5)
    
    async def run_load_test(self, total_requests: int = 10000, concurrency: int = 200):
        """Run the load test with specified concurrency"""
        print(f"Starting OPTIMIZED load test with {total_requests} requests and concurrency {concurrency}")
        print(f"Target URL: {self.base_url}")
        print(f"Expected CPU usage: 800%+ (multiprocessing enabled)")
        
        self.start_time = time.time()
        
        # Start CPU monitoring
        cpu_monitor_task = asyncio.create_task(self.monitor_cpu(300))  # Monitor for 5 minutes
        
        # Create semaphore to limit concurrent requests
        semaphore = asyncio.Semaphore(concurrency)
        
        async def bounded_request(session, request_id):
            async with semaphore:
                return await self.make_request(session, request_id)
        
        async with aiohttp.ClientSession() as session:
            # Create all tasks
            tasks = [
                bounded_request(session, i) 
                for i in range(total_requests)
            ]
            
            # Execute all tasks concurrently
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Process results
            for result in results:
                if isinstance(result, Exception):
                    self.errors.append({
                        "error": str(result),
                        "timestamp": time.time()
                    })
                else:
                    self.results.append(result)
                    if result["status"] == "error":
                        self.errors.append(result)
        
        self.end_time = time.time()
        
        # Stop CPU monitoring
        cpu_monitor_task.cancel()
        
        self.print_summary()
    
    def print_summary(self):
        """Print test summary"""
        duration = self.end_time - self.start_time
        total_requests = len(self.results)
        successful_requests = len([r for r in self.results if r["status"] == "success"])
        failed_requests = len(self.errors)
        
        print("\n" + "="*70)
        print("OPTIMIZED LOAD TEST SUMMARY")
        print("="*70)
        print(f"Total requests: {total_requests}")
        print(f"Successful requests: {successful_requests}")
        print(f"Failed requests: {failed_requests}")
        print(f"Success rate: {(successful_requests/total_requests)*100:.2f}%")
        print(f"Total duration: {duration:.2f} seconds")
        print(f"Requests per second: {total_requests/duration:.2f}")
        
        # CPU usage analysis
        if self.cpu_samples:
            avg_cpu = sum(self.cpu_samples) / len(self.cpu_samples)
            max_cpu = max(self.cpu_samples)
            print(f"Average CPU usage: {avg_cpu:.1f}%")
            print(f"Peak CPU usage: {max_cpu:.1f}%")
            
            # Check if we achieved 800%+ CPU usage
            if max_cpu >= 800:
                print("✅ SUCCESS: Achieved 800%+ CPU usage with multiprocessing!")
            else:
                print(f"⚠️  CPU usage below target (800%+). Peak: {max_cpu:.1f}%")
        
        if self.errors:
            print(f"\nFirst 5 errors:")
            for error in self.errors[:5]:
                print(f"  - {error}")
        
        # Check for race conditions (should be none in optimized version)
        successful_results = [r for r in self.results if r["status"] == "success"]
        if successful_results:
            counters = [r["data"].get("shared_counter", 0) for r in successful_results]
            unique_counters = len(set(counters))
            if unique_counters == len(counters):
                print(f"\n✅ NO RACE CONDITIONS DETECTED!")
                print(f"All {len(counters)} counter values are unique - locks working correctly")
            else:
                print(f"\n❌ RACE CONDITIONS STILL PRESENT!")
                print(f"Expected {len(counters)} unique counter values, got {unique_counters}")
    
    async def get_stats(self):
        """Get current system stats"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.base_url}/api/stats") as response:
                    return await response.json()
        except Exception as e:
            print(f"Error getting stats: {e}")
            return None
    
    async def run_cpu_stress_test(self):
        """Run CPU stress test to verify multiprocessing"""
        print("\nRunning CPU stress test...")
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.base_url}/api/cpu-stress") as response:
                    data = await response.json()
                    print(f"CPU stress test completed: {data['tasks_completed']} tasks")
                    print(f"Process count: {data['process_count']}")
                    return data
        except Exception as e:
            print(f"CPU stress test failed: {e}")
            return None

async def main():
    """Main function to run the optimized load test"""
    tester = OptimizedLoadTester()
    
    # Get initial stats
    print("Getting initial system stats...")
    initial_stats = await tester.get_stats()
    if initial_stats:
        print(f"Initial memory usage: {initial_stats['memory_usage_mb']:.2f} MB")
        print(f"Initial memory tracking size: {initial_stats['memory_tracking_size']}")
        print(f"Initial shared counter: {initial_stats['shared_counter']}")
        print(f"Process count: {initial_stats['process_count']}")
        print(f"Optimization enabled: {initial_stats.get('optimization', 'unknown')}")
    
    # Run CPU stress test first
    await tester.run_cpu_stress_test()
    
    # Run the main load test
    await tester.run_load_test(total_requests=10000, concurrency=200)
    
    # Get final stats
    print("\nGetting final system stats...")
    final_stats = await tester.get_stats()
    if final_stats:
        print(f"Final memory usage: {final_stats['memory_usage_mb']:.2f} MB")
        print(f"Final memory tracking size: {final_stats['memory_tracking_size']}")
        print(f"Final shared counter: {final_stats['shared_counter']}")
        
        if initial_stats:
            memory_increase = final_stats['memory_usage_mb'] - initial_stats['memory_usage_mb']
            print(f"Memory increase: {memory_increase:.2f} MB")
            print(f"Memory tracking objects added: {final_stats['memory_tracking_size'] - initial_stats['memory_tracking_size']}")
            
            # Check if memory leak is fixed
            if memory_increase < 100:  # Less than 100MB increase is acceptable
                print("✅ MEMORY LEAK FIXED: Memory usage increase is minimal")
            else:
                print(f"⚠️  Memory usage increased by {memory_increase:.2f} MB - may need further optimization")

if __name__ == "__main__":
    asyncio.run(main())
