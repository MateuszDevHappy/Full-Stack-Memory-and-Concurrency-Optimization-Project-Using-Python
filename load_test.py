#!/usr/bin/env python3
"""
Load testing script for the Memory & Concurrency Test Dashboard
This script will make 5,000 requests to test memory leaks and race conditions
"""

import asyncio
import aiohttp
import time
import json
import random
from typing import List, Dict, Any

class LoadTester:
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.results = []
        self.errors = []
        self.start_time = None
        self.end_time = None
        
    async def make_request(self, session: aiohttp.ClientSession, request_id: int) -> Dict[str, Any]:
        """Make a single API request"""
        n = random.randint(40, 49)  # Random Fibonacci input
        
        try:
            async with session.post(
                f"{self.base_url}/api/compute",
                json={"n": n},
                timeout=aiohttp.ClientTimeout(total=30)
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
    
    async def run_load_test(self, total_requests: int = 5000, concurrency: int = 100):
        """Run the load test with specified concurrency"""
        print(f"Starting load test with {total_requests} requests and concurrency {concurrency}")
        print(f"Target URL: {self.base_url}")
        
        self.start_time = time.time()
        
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
        self.print_summary()
    
    def print_summary(self):
        """Print test summary"""
        duration = self.end_time - self.start_time
        total_requests = len(self.results)
        successful_requests = len([r for r in self.results if r["status"] == "success"])
        failed_requests = len(self.errors)
        
        print("\n" + "="*60)
        print("LOAD TEST SUMMARY")
        print("="*60)
        print(f"Total requests: {total_requests}")
        print(f"Successful requests: {successful_requests}")
        print(f"Failed requests: {failed_requests}")
        print(f"Success rate: {(successful_requests/total_requests)*100:.2f}%")
        print(f"Total duration: {duration:.2f} seconds")
        print(f"Requests per second: {total_requests/duration:.2f}")
        
        if self.errors:
            print(f"\nFirst 5 errors:")
            for error in self.errors[:5]:
                print(f"  - {error}")
        
        # Check for race conditions in shared counter
        successful_results = [r for r in self.results if r["status"] == "success"]
        if successful_results:
            counters = [r["data"].get("shared_counter", 0) for r in successful_results]
            if len(set(counters)) != len(counters):
                print(f"\n⚠️  RACE CONDITION DETECTED!")
                print(f"Expected {len(counters)} unique counter values, got {len(set(counters))}")
                print(f"Counter values: {sorted(set(counters))[:10]}...")
    
    async def get_stats(self):
        """Get current system stats"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.base_url}/api/stats") as response:
                    return await response.json()
        except Exception as e:
            print(f"Error getting stats: {e}")
            return None

async def main():
    """Main function to run the load test"""
    tester = LoadTester()
    
    # Get initial stats
    print("Getting initial system stats...")
    initial_stats = await tester.get_stats()
    if initial_stats:
        print(f"Initial memory usage: {initial_stats['memory_usage_mb']:.2f} MB")
        print(f"Initial memory leak size: {initial_stats['memory_leak_size']}")
        print(f"Initial shared counter: {initial_stats['shared_counter']}")
    
    # Run the load test
    await tester.run_load_test(total_requests=5000, concurrency=100)
    
    # Get final stats
    print("\nGetting final system stats...")
    final_stats = await tester.get_stats()
    if final_stats:
        print(f"Final memory usage: {final_stats['memory_usage_mb']:.2f} MB")
        print(f"Final memory leak size: {final_stats['memory_leak_size']}")
        print(f"Final shared counter: {final_stats['shared_counter']}")
        
        if initial_stats:
            memory_increase = final_stats['memory_usage_mb'] - initial_stats['memory_usage_mb']
            print(f"Memory increase: {memory_increase:.2f} MB")
            print(f"Memory leak objects added: {final_stats['memory_leak_size'] - initial_stats['memory_leak_size']}")

if __name__ == "__main__":
    asyncio.run(main())
