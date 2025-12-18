import os
import sys
import asyncio
import threading
import multiprocessing
import weakref
import gc
import time
import json
from typing import Dict, List, Any
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import psutil

# Global variables for intentional issues
memory_leak_data = []  # This will cause memory leaks
shared_counter = 0    # Race condition without lock
request_count = 0     # Another shared variable for race conditions

# Memoization cache for Fibonacci
fib_cache = {}

def fibonacci_with_memoization(n: int) -> int:
    """Calculate Fibonacci with memoization - CPU bound operation"""
    if n in fib_cache:
        return fib_cache[n]
    
    if n <= 1:
        result = n
    else:
        result = fibonacci_with_memoization(n - 1) + fibonacci_with_memoization(n - 2)
    
    fib_cache[n] = result
    return result

def fibonacci_cpu_bound(n: int) -> Dict[str, Any]:
    """CPU-bound Fibonacci calculation that will stress the system"""
    start_time = time.time()
    
    # Simulate additional CPU work
    result = fibonacci_with_memoization(n)
    
    # Add some more CPU-intensive work
    for i in range(1000):
        _ = sum(range(i))
    
    end_time = time.time()
    
    return {
        "fibonacci_result": result,
        "computation_time": end_time - start_time,
        "input_n": n
    }

def cpu_intensive_thread_work(n: int) -> Dict[str, Any]:
    """Thread-based CPU work to demonstrate GIL limitations"""
    def thread_worker():
        nonlocal result
        result = fibonacci_cpu_bound(n)
    
    result = {}
    thread = threading.Thread(target=thread_worker)
    thread.start()
    thread.join()
    
    return result

# FastAPI app
app = FastAPI(title="Memory & Concurrency Test Dashboard")

# Mount static files (only if directory exists)
if os.path.exists("static") and os.path.isdir("static"):
    app.mount("/static", StaticFiles(directory="static"), name="static")

# Templates
templates = Jinja2Templates(directory="templates")

@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    """Main dashboard page"""
    return templates.TemplateResponse("dashboard.html", {"request": request})

@app.post("/api/compute")
async def compute_fibonacci(request: Request):
    """API endpoint that introduces memory leak and race conditions"""
    global memory_leak_data, shared_counter, request_count
    
    try:
        data = await request.json()
        n = data.get("n", 40)
        
        # Race condition: increment shared counter without lock
        shared_counter += 1
        request_count += 1
        
        # Memory leak: append large objects to global list
        large_object = {
            "data": [i for i in range(10000)],  # Large list
            "timestamp": time.time(),
            "request_id": request_count,
            "fibonacci_input": n
        }
        memory_leak_data.append(large_object)
        
        # CPU-bound work using threads (demonstrates GIL limitations)
        result = cpu_intensive_thread_work(n)
        
        # Add race condition: read shared counter without synchronization
        current_counter = shared_counter
        
        return JSONResponse({
            "result": result,
            "shared_counter": current_counter,
            "request_count": request_count,
            "memory_leak_size": len(memory_leak_data),
            "status": "success"
        })
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/stats")
async def get_stats():
    """Get system statistics"""
    global memory_leak_data, shared_counter, request_count
    
    process = psutil.Process()
    memory_info = process.memory_info()
    
    return JSONResponse({
        "memory_leak_size": len(memory_leak_data),
        "shared_counter": shared_counter,
        "request_count": request_count,
        "memory_usage_mb": memory_info.rss / 1024 / 1024,
        "cpu_percent": process.cpu_percent(),
        "fib_cache_size": len(fib_cache)
    })

@app.post("/api/reset")
async def reset_data():
    """Reset all data (for testing purposes)"""
    global memory_leak_data, shared_counter, request_count, fib_cache
    
    memory_leak_data.clear()
    shared_counter = 0
    request_count = 0
    fib_cache.clear()
    gc.collect()
    
    return JSONResponse({"status": "reset_complete"})

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
