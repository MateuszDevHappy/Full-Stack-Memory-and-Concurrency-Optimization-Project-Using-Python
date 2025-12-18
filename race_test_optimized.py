#!/usr/bin/env python3
"""
Race condition testing script for OPTIMIZED version
This script will run 10,000 iterations to verify race conditions are fixed
"""

import asyncio
import aiohttp
import time
import json
import random
from typing import List, Dict, Any

class OptimizedRaceConditionTester:
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.iteration_count = 0
        self.race_conditions_detected = 0
        self.last_counter_value = 0
        self.start_time = None
        self.counter_history = []
        
    async def make_concurrent_requests(self, session: aiohttp.ClientSession, num_requests: int = 20) -> List[Dict[str, Any]]:
        """Make multiple concurrent requests to test race condition fixes"""
        tasks = []
        
        for i in range(num_requests):
            n = random.randint(40, 45)  # Smaller n for faster requests
            task = self.make_single_request(session, i, n)
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Filter out exceptions and return valid results
        valid_results = []
        for result in results:
            if isinstance(result, dict) and result.get("status") == "success":
                valid_results.append(result)
        
        return valid_results
    
    async def make_single_request(self, session: aiohttp.ClientSession, request_id: int, n: int) -> Dict[str, Any]:
        """Make a single API request"""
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
    
    def check_for_race_condition(self, results: List[Dict[str, Any]]) -> bool:
        """Check if race conditions occurred in the results"""
        if not results:
            return False
        
        # Extract counter values
        counter_values = []
        for result in results:
            counter = result["data"].get("shared_counter", 0)
            counter_values.append(counter)
        
        # Store counter history for analysis
        self.counter_history.extend(counter_values)
        
        # Check for duplicate counter values (race condition)
        if len(set(counter_values)) != len(counter_values):
            self.race_conditions_detected += 1
            print(f"🚨 RACE CONDITION DETECTED!")
            print(f"   Iteration: {self.iteration_count}")
            print(f"   Counter values: {sorted(counter_values)}")
            print(f"   Expected {len(counter_values)} unique values, got {len(set(counter_values))}")
            return True
        
        # Check for counter gaps (another type of race condition)
        sorted_counters = sorted(counter_values)
        for i in range(1, len(sorted_counters)):
            if sorted_counters[i] - sorted_counters[i-1] > 1:
                self.race_conditions_detected += 1
                print(f"🚨 COUNTER GAP DETECTED!")
                print(f"   Iteration: {self.iteration_count}")
                print(f"   Counter gap: {sorted_counters[i-1]} -> {sorted_counters[i]}")
                return True
        
        return False
    
    def analyze_counter_sequence(self):
        """Analyze the counter sequence for patterns"""
        if not self.counter_history:
            return
        
        # Sort all counter values
        sorted_counters = sorted(self.counter_history)
        
        # Check for gaps in the sequence
        gaps = []
        for i in range(1, len(sorted_counters)):
            if sorted_counters[i] - sorted_counters[i-1] > 1:
                gaps.append((sorted_counters[i-1], sorted_counters[i]))
        
        # Check for duplicates
        duplicates = len(sorted_counters) - len(set(sorted_counters))
        
        print(f"\nCounter Analysis:")
        print(f"  Total counter values: {len(sorted_counters)}")
        print(f"  Unique counter values: {len(set(sorted_counters))}")
        print(f"  Duplicates found: {duplicates}")
        print(f"  Gaps found: {len(gaps)}")
        
        if gaps:
            print(f"  Gap details: {gaps[:5]}...")  # Show first 5 gaps
        
        if duplicates == 0 and len(gaps) == 0:
            print("  ✅ Perfect counter sequence - no race conditions!")
        else:
            print("  ❌ Counter sequence issues detected")
    
    async def run_race_test(self, max_iterations: int = 10000, requests_per_iteration: int = 20):
        """Run race condition test for many iterations"""
        print(f"Starting OPTIMIZED race condition test...")
        print(f"Max iterations: {max_iterations}")
        print(f"Requests per iteration: {requests_per_iteration}")
        print(f"Target URL: {self.base_url}")
        print(f"Expected result: NO race conditions (locks implemented)")
        
        self.start_time = time.time()
        
        async with aiohttp.ClientSession() as session:
            while self.iteration_count < max_iterations:
                self.iteration_count += 1
                
                # Make concurrent requests
                results = await self.make_concurrent_requests(session, requests_per_iteration)
                
                # Check for race conditions
                race_detected = self.check_for_race_condition(results)
                
                # Print progress every 100 iterations
                if self.iteration_count % 100 == 0:
                    elapsed = time.time() - self.start_time
                    print(f"Iteration {self.iteration_count}: {len(results)} successful requests, "
                          f"{self.race_conditions_detected} race conditions detected, "
                          f"{elapsed:.1f}s elapsed")
                
                # Stop if race condition detected (shouldn't happen in optimized version)
                if race_detected:
                    print(f"\n❌ Race condition detected after {self.iteration_count} iterations!")
                    print("This indicates the optimization failed.")
                    break
                
                # Small delay to prevent overwhelming the server
                await asyncio.sleep(0.01)
        
        self.print_summary()
        self.analyze_counter_sequence()
    
    def print_summary(self):
        """Print test summary"""
        duration = time.time() - self.start_time
        
        print("\n" + "="*70)
        print("OPTIMIZED RACE CONDITION TEST SUMMARY")
        print("="*70)
        print(f"Total iterations: {self.iteration_count}")
        print(f"Race conditions detected: {self.race_conditions_detected}")
        print(f"Total duration: {duration:.2f} seconds")
        print(f"Iterations per second: {self.iteration_count/duration:.2f}")
        
        if self.race_conditions_detected == 0:
            print(f"✅ Test PASSED - No race conditions detected in {self.iteration_count} iterations!")
            print("✅ Locks and synchronization are working correctly!")
        else:
            print(f"❌ Test FAILED - {self.race_conditions_detected} race conditions detected")
            print("❌ Optimization needs further work")

async def main():
    """Main function to run the optimized race condition test"""
    tester = OptimizedRaceConditionTester()
    await tester.run_race_test(max_iterations=10000, requests_per_iteration=20)

if __name__ == "__main__":
    asyncio.run(main())
