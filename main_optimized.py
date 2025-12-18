import os
import sys
import asyncio
import threading
import multiprocessing
import weakref
import gc
import time
import json
from typing import Dict, List, Any, Optional
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
import psutil
from concurrent.futures import ProcessPoolExecutor
import functools
from contextlib import asynccontextmanager
from collections import OrderedDict

# Global variables - OPTIMIZED VERSION
# Using OrderedDict with size limits to prevent memory leaks
memory_tracking = OrderedDict()
request_data_cache = OrderedDict()

# Thread-safe counters with locks
shared_counter_lock = asyncio.Lock()
shared_counter = 0
request_count_lock = asyncio.Lock()
request_count = 0

# Process pool for CPU-bound work
process_pool = None

# Memoization cache for Fibonacci (thread-safe)
fib_cache_lock = threading.Lock()
fib_cache = {}

# Memory management settings
MAX_MEMORY_TRACKING_SIZE = 1000
MEMORY_CLEANUP_THRESHOLD = 500

def fibonacci_with_memoization(n: int) -> int:
    """Calculate Fibonacci with memoization - CPU bound operation"""
    with fib_cache_lock:
        if n in fib_cache:
            return fib_cache[n]
    
    if n <= 1:
        result = n
    else:
        result = fibonacci_with_memoization(n - 1) + fibonacci_with_memoization(n - 2)
    
    with fib_cache_lock:
        fib_cache[n] = result
    return result

def fibonacci_cpu_bound_process(n: int) -> Dict[str, Any]:
    """CPU-bound Fibonacci calculation using multiprocessing"""
    start_time = time.time()
    
    # Calculate Fibonacci
    result = fibonacci_with_memoization(n)
    
    # Additional CPU-intensive work to maximize CPU usage
    for i in range(3000):  # Increased for more CPU load
        _ = sum(range(i))
    
    end_time = time.time()
    
    return {
        "fibonacci_result": result,
        "computation_time": end_time - start_time,
        "input_n": n,
        "process_id": os.getpid()
    }

async def fibonacci_cpu_bound_async(n: int) -> Dict[str, Any]:
    """Async wrapper for CPU-bound work using process pool"""
    global process_pool
    
    if process_pool is None:
        # Create process pool with number of CPU cores
        num_processes = multiprocessing.cpu_count()
        process_pool = ProcessPoolExecutor(max_workers=num_processes)
    
    # Run CPU-bound work in process pool
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(
        process_pool, 
        fibonacci_cpu_bound_process, 
        n
    )
    
    return result

def cleanup_memory_tracking():
    """Clean up old memory tracking entries to prevent memory leaks"""
    global memory_tracking
    
    if len(memory_tracking) > MAX_MEMORY_TRACKING_SIZE:
        # Remove oldest entries, keep only the most recent ones
        items_to_remove = len(memory_tracking) - MEMORY_CLEANUP_THRESHOLD
        for _ in range(items_to_remove):
            memory_tracking.popitem(last=False)  # Remove oldest

def cleanup_request_cache():
    """Clean up old request cache entries"""
    global request_data_cache
    
    if len(request_data_cache) > MAX_MEMORY_TRACKING_SIZE:
        items_to_remove = len(request_data_cache) - MEMORY_CLEANUP_THRESHOLD
        for _ in range(items_to_remove):
            request_data_cache.popitem(last=False)

# Lifespan context manager for FastAPI
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan"""
    # Startup
    global process_pool
    num_processes = multiprocessing.cpu_count()
    process_pool = ProcessPoolExecutor(max_workers=num_processes)
    print(f"Started process pool with {num_processes} workers")
    print(f"System: {num_processes} CPU cores available")
    print(f"Memory management: Max {MAX_MEMORY_TRACKING_SIZE} tracking entries")
    
    yield
    
    # Shutdown
    if process_pool:
        process_pool.shutdown(wait=True)
        print("Process pool shutdown complete")

# FastAPI app
app = FastAPI(title="Optimized Memory & Concurrency Test Dashboard", lifespan=lifespan)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for development
    allow_credentials=True,
    allow_methods=["*"],  # Allow all methods
    allow_headers=["*"],  # Allow all headers
)

# Mount static files (only if directory exists)
if os.path.exists("static") and os.path.isdir("static"):
    app.mount("/static", StaticFiles(directory="static"), name="static")

# Templates
templates = Jinja2Templates(directory="templates")

@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    """Main dashboard page"""
    return templates.TemplateResponse("dashboard.html", {"request": request})

@app.get("/test", response_class=HTMLResponse)
async def test_page():
    """Simple API test page"""
    with open("test_api.html", "r") as f:
        content = f.read()
    return HTMLResponse(content=content)

@app.post("/api/compute")
async def compute_fibonacci(request: Request):
    """OPTIMIZED API endpoint - fixes memory leaks and race conditions"""
    global shared_counter, request_count
    
    try:
        data = await request.json()
        n = data.get("n", 40)
        
        # Validate input
        if n < 1 or n > 50:
            raise HTTPException(status_code=400, detail="n must be between 1 and 50")
        
        # Thread-safe counter increment with lock
        async with shared_counter_lock:
            shared_counter += 1
            current_counter = shared_counter
        
        async with request_count_lock:
            request_count += 1
            current_request_count = request_count
        
        # OPTIMIZED: Use size-limited tracking with automatic cleanup
        request_id = f"req_{current_request_count}_{int(time.time())}"
        
        # Store minimal data for tracking
        temp_data = {
            "request_id": request_id,
            "timestamp": time.time(),
            "fibonacci_input": n,
            "counter_value": current_counter
        }
        
        # Store with automatic cleanup to prevent memory leaks
        memory_tracking[request_id] = temp_data
        
        # Clean up old entries if needed
        cleanup_memory_tracking()
        
        # CPU-bound work using multiprocessing (breaks GIL limitations)
        result = await fibonacci_cpu_bound_async(n)
        
        # Periodic garbage collection to prevent memory buildup
        if current_request_count % 50 == 0:  # More frequent cleanup
            gc.collect()
        
        return JSONResponse({
            "result": result,
            "shared_counter": current_counter,
            "request_count": current_request_count,
            "memory_tracking_size": len(memory_tracking),
            "status": "success",
            "optimization": "enabled",
            "memory_management": "active"
        })
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/stats")
async def get_stats():
    """Get system statistics"""
    global shared_counter, request_count, fib_cache
    
    process = psutil.Process()
    memory_info = process.memory_info()
    
    # Get CPU usage across all processes
    cpu_percent = psutil.cpu_percent(interval=0.1)
    
    # Get system memory info
    system_memory = psutil.virtual_memory()
    
    return JSONResponse({
        "memory_tracking_size": len(memory_tracking),
        "shared_counter": shared_counter,
        "request_count": request_count,
        "memory_usage_mb": memory_info.rss / 1024 / 1024,
        "cpu_percent": cpu_percent,
        "fib_cache_size": len(fib_cache),
        "process_count": multiprocessing.cpu_count(),
        "system_memory_percent": system_memory.percent,
        "available_memory_mb": system_memory.available / 1024 / 1024,
        "optimization": "enabled",
        "memory_management": "active"
    })

@app.post("/api/reset")
async def reset_data():
    """Reset all data (for testing purposes)"""
    global shared_counter, request_count, fib_cache
    
    async with shared_counter_lock:
        shared_counter = 0
    
    async with request_count_lock:
        request_count = 0
    
    with fib_cache_lock:
        fib_cache.clear()
    
    # Clear tracking dictionaries
    memory_tracking.clear()
    request_data_cache.clear()
    
    # Force garbage collection
    gc.collect()
    
    return JSONResponse({
        "status": "reset_complete", 
        "optimization": "enabled",
        "memory_management": "active"
    })

@app.get("/api/cpu-stress")
async def cpu_stress_test():
    """Additional endpoint to stress test CPU usage"""
    global process_pool
    
    if process_pool is None:
        num_processes = multiprocessing.cpu_count()
        process_pool = ProcessPoolExecutor(max_workers=num_processes)
    
    # Create multiple CPU-intensive tasks
    tasks = []
    cpu_count = multiprocessing.cpu_count()
    
    # Create 2x CPU cores worth of tasks for maximum usage
    for i in range(cpu_count * 2):
        n = 40 + (i % 10)  # Vary the Fibonacci input
        task = fibonacci_cpu_bound_async(n)
        tasks.append(task)
    
    # Run all tasks concurrently
    start_time = time.time()
    results = await asyncio.gather(*tasks)
    end_time = time.time()
    
    return JSONResponse({
        "status": "cpu_stress_complete",
        "tasks_completed": len(results),
        "process_count": cpu_count,
        "total_time": end_time - start_time,
        "tasks_per_second": len(results) / (end_time - start_time),
        "results": results[:5]  # Return first 5 results
    })

@app.get("/api/memory-info")
async def get_memory_info():
    """Get detailed memory information"""
    process = psutil.Process()
    memory_info = process.memory_info()
    system_memory = psutil.virtual_memory()
    
    return JSONResponse({
        "process_memory_mb": memory_info.rss / 1024 / 1024,
        "process_memory_percent": (memory_info.rss / system_memory.total) * 100,
        "system_memory_percent": system_memory.percent,
        "available_memory_mb": system_memory.available / 1024 / 1024,
        "total_memory_mb": system_memory.total / 1024 / 1024,
        "memory_tracking_entries": len(memory_tracking),
        "max_tracking_size": MAX_MEMORY_TRACKING_SIZE,
        "cleanup_threshold": MEMORY_CLEANUP_THRESHOLD
    })

@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return JSONResponse({
        "status": "healthy",
        "timestamp": time.time(),
        "uptime": time.time() - start_time if 'start_time' in globals() else 0,
        "optimization": "enabled",
        "memory_management": "active"
    })

if __name__ == "__main__":
    import uvicorn
    
    # Set start time for uptime calculation
    start_time = time.time()
    
    print("Starting Optimized Memory & Concurrency Test Dashboard")
    print("=" * 60)
    print(f"CPU Cores: {multiprocessing.cpu_count()}")
    print(f"Memory Management: Active")
    print(f"Race Condition Prevention: Enabled")
    print(f"Multiprocessing: Enabled")
    print("=" * 60)
    
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")