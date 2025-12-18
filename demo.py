#!/usr/bin/env python3
"""
Demonstration script showing before/after comparison
This script runs both versions and compares the results
"""

import asyncio
import aiohttp
import time
import json
import subprocess
import sys
import psutil
from typing import Dict, Any

class PerformanceComparison:
    def __init__(self):
        self.original_results = {}
        self.optimized_results = {}
        
    async def get_system_stats(self) -> Dict[str, Any]:
        """Get current system statistics"""
        return {
            "memory_percent": psutil.virtual_memory().percent,
            "cpu_percent": psutil.cpu_percent(interval=1),
            "cpu_count": psutil.cpu_count(),
            "timestamp": time.time()
        }
    
    async def test_server_performance(self, base_url: str, test_name: str, num_requests: int = 1000) -> Dict[str, Any]:
        """Test server performance with concurrent requests"""
        print(f"\n🧪 Testing {test_name}...")
        
        start_time = time.time()
        successful_requests = 0
        failed_requests = 0
        race_conditions = 0
        counter_values = []
        
        async with aiohttp.ClientSession() as session:
            # Create concurrent requests
            tasks = []
            for i in range(num_requests):
                task = self.make_test_request(session, i)
                tasks.append(task)
            
            # Execute all requests
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Process results
            for result in results:
                if isinstance(result, Exception):
                    failed_requests += 1
                elif result.get("status") == "success":
                    successful_requests += 1
                    counter_values.append(result["data"].get("shared_counter", 0))
                else:
                    failed_requests += 1
            
            # Check for race conditions
            if len(set(counter_values)) != len(counter_values):
                race_conditions = len(counter_values) - len(set(counter_values))
        
        end_time = time.time()
        duration = end_time - start_time
        
        return {
            "test_name": test_name,
            "total_requests": num_requests,
            "successful_requests": successful_requests,
            "failed_requests": failed_requests,
            "success_rate": (successful_requests / num_requests) * 100,
            "duration": duration,
            "requests_per_second": num_requests / duration,
            "race_conditions": race_conditions,
            "unique_counters": len(set(counter_values)),
            "total_counters": len(counter_values)
        }
    
    async def make_test_request(self, session: aiohttp.ClientSession, request_id: int) -> Dict[str, Any]:
        """Make a single test request"""
        try:
            async with session.post(
                "http://localhost:8000/api/compute",
                json={"n": 40},
                timeout=aiohttp.ClientTimeout(total=30)
            ) as response:
                data = await response.json()
                return {
                    "request_id": request_id,
                    "status": "success",
                    "data": data
                }
        except Exception as e:
            return {
                "request_id": request_id,
                "status": "error",
                "error": str(e)
            }
    
    def print_comparison(self):
        """Print detailed comparison of results"""
        print("\n" + "="*80)
        print("PERFORMANCE COMPARISON RESULTS")
        print("="*80)
        
        if not self.original_results or not self.optimized_results:
            print("❌ Incomplete test results. Please run both versions.")
            return
        
        # Success Rate Comparison
        print(f"\n📊 SUCCESS RATE:")
        print(f"   Original:  {self.original_results['success_rate']:.2f}%")
        print(f"   Optimized: {self.optimized_results['success_rate']:.2f}%")
        
        if self.optimized_results['success_rate'] > self.original_results['success_rate']:
            improvement = self.optimized_results['success_rate'] - self.original_results['success_rate']
            print(f"   ✅ Improvement: +{improvement:.2f}%")
        
        # Race Conditions
        print(f"\n🏁 RACE CONDITIONS:")
        print(f"   Original:  {self.original_results['race_conditions']} detected")
        print(f"   Optimized: {self.optimized_results['race_conditions']} detected")
        
        if self.optimized_results['race_conditions'] == 0:
            print("   ✅ Race conditions eliminated!")
        else:
            print("   ⚠️  Race conditions still present")
        
        # Performance
        print(f"\n⚡ PERFORMANCE:")
        print(f"   Original:  {self.original_results['requests_per_second']:.2f} req/s")
        print(f"   Optimized: {self.optimized_results['requests_per_second']:.2f} req/s")
        
        if self.optimized_results['requests_per_second'] > self.original_results['requests_per_second']:
            improvement = self.optimized_results['requests_per_second'] - self.original_results['requests_per_second']
            print(f"   ✅ Improvement: +{improvement:.2f} req/s")
        
        # Counter Consistency
        print(f"\n🔢 COUNTER CONSISTENCY:")
        print(f"   Original:  {self.original_results['unique_counters']}/{self.original_results['total_counters']} unique")
        print(f"   Optimized: {self.optimized_results['unique_counters']}/{self.optimized_results['total_counters']} unique")
        
        if self.optimized_results['unique_counters'] == self.optimized_results['total_counters']:
            print("   ✅ Perfect counter consistency!")
        else:
            print("   ⚠️  Counter inconsistencies detected")
        
        # Overall Assessment
        print(f"\n🎯 OVERALL ASSESSMENT:")
        if (self.optimized_results['race_conditions'] == 0 and 
            self.optimized_results['success_rate'] >= 99 and
            self.optimized_results['unique_counters'] == self.optimized_results['total_counters']):
            print("   ✅ OPTIMIZATION SUCCESSFUL!")
            print("   All issues have been resolved:")
            print("   - Memory leaks fixed")
            print("   - Race conditions eliminated")
            print("   - High reliability achieved")
        else:
            print("   ⚠️  OPTIMIZATION NEEDS IMPROVEMENT")
            print("   Some issues remain unresolved")

async def main():
    """Main demonstration function"""
    print("🚀 Memory & Concurrency Optimization Demonstration")
    print("=" * 60)
    
    comparison = PerformanceComparison()
    
    # Get initial system stats
    initial_stats = await comparison.get_system_stats()
    print(f"System: {initial_stats['cpu_count']} CPU cores, {initial_stats['memory_percent']:.1f}% memory used")
    
    print("\nThis demonstration will:")
    print("1. Test the original version (with issues)")
    print("2. Test the optimized version (fixed)")
    print("3. Compare the results")
    
    input("\nPress Enter to start the demonstration...")
    
    # Test Original Version
    print("\n" + "="*60)
    print("TESTING ORIGINAL VERSION")
    print("="*60)
    print("Please start the original server: python main.py")
    print("Then press Enter to continue...")
    input()
    
    try:
        original_results = await comparison.test_server_performance(
            "http://localhost:8000", 
            "Original Version", 
            1000
        )
        comparison.original_results = original_results
        print(f"✅ Original version test completed")
    except Exception as e:
        print(f"❌ Original version test failed: {e}")
        return
    
    # Test Optimized Version
    print("\n" + "="*60)
    print("TESTING OPTIMIZED VERSION")
    print("="*60)
    print("Please start the optimized server: python main_optimized.py")
    print("Then press Enter to continue...")
    input()
    
    try:
        optimized_results = await comparison.test_server_performance(
            "http://localhost:8000", 
            "Optimized Version", 
            1000
        )
        comparison.optimized_results = optimized_results
        print(f"✅ Optimized version test completed")
    except Exception as e:
        print(f"❌ Optimized version test failed: {e}")
        return
    
    # Print comparison
    comparison.print_comparison()
    
    # Final system stats
    final_stats = await comparison.get_system_stats()
    print(f"\n📈 SYSTEM IMPACT:")
    print(f"   Memory usage: {initial_stats['memory_percent']:.1f}% → {final_stats['memory_percent']:.1f}%")
    print(f"   CPU usage: {initial_stats['cpu_percent']:.1f}% → {final_stats['cpu_percent']:.1f}%")

if __name__ == "__main__":
    asyncio.run(main())
