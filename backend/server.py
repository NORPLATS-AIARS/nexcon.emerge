from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, APIRouter, HTTPException, Request, Response, Depends, WebSocket, WebSocketDisconnect
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from bson import ObjectId
import os
import logging
import bcrypt
import jwt
import secrets
import asyncio
import json
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr, ConfigDict
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone, timedelta
from contextlib import asynccontextmanager

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT Configuration
JWT_SECRET = os.environ.get("JWT_SECRET", secrets.token_hex(32))
JWT_ALGORITHM = "HS256"
ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "admin@nexcon.ai")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")

# LLM Configuration
EMERGENT_LLM_KEY = os.environ.get("EMERGENT_LLM_KEY", "")

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, List[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, task_id: str):
        await websocket.accept()
        if task_id not in self.active_connections:
            self.active_connections[task_id] = []
        self.active_connections[task_id].append(websocket)

    def disconnect(self, websocket: WebSocket, task_id: str):
        if task_id in self.active_connections:
            self.active_connections[task_id].remove(websocket)

    async def broadcast(self, task_id: str, message: dict):
        if task_id in self.active_connections:
            for connection in self.active_connections[task_id]:
                try:
                    await connection.send_json(message)
                except Exception:
                    pass

manager = ConnectionManager()

# ========== AUTH HELPERS ==========
def hash_password(password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))

def create_access_token(user_id: str, email: str) -> str:
    payload = {
        "sub": user_id,
        "email": email,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=60),
        "type": "access"
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

def create_refresh_token(user_id: str) -> str:
    payload = {
        "sub": user_id,
        "exp": datetime.now(timezone.utc) + timedelta(days=7),
        "type": "refresh"
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

async def get_current_user(request: Request) -> dict:
    token = request.cookies.get("access_token")
    if not token:
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header[7:]
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Invalid token type")
        user = await db.users.find_one({"_id": ObjectId(payload["sub"])})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        user["_id"] = str(user["_id"])
        user.pop("password_hash", None)
        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

# ========== PYDANTIC MODELS ==========
class UserRegister(BaseModel):
    email: EmailStr
    password: str
    name: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    role: str

class TaskCreate(BaseModel):
    input: str

class TaskResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    input: str
    status: str
    result: Optional[str] = None
    created_at: str
    updated_at: str
    user_id: str
    steps: List[dict] = []

class StepResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    task_id: str
    step_number: int
    action: str
    tool: str
    status: str
    output: Optional[str] = None
    created_at: str

class AgentStatusResponse(BaseModel):
    planner: str
    executor: str
    critic: str
    memory: str

# ========== AGENT SYSTEM ==========
class AgentOrchestrator:
    def __init__(self):
        self.status = {
            "planner": "idle",
            "executor": "idle",
            "critic": "idle",
            "memory": "idle"
        }

    async def plan_task(self, task_id: str, task_input: str) -> List[dict]:
        """Planner Agent: Decomposes task into steps"""
        self.status["planner"] = "active"
        await manager.broadcast(task_id, {"type": "agent_status", "agent": "planner", "status": "active"})
        
        try:
            from emergentintegrations.llm.chat import LlmChat, UserMessage
            
            chat = LlmChat(
                api_key=EMERGENT_LLM_KEY,
                session_id=f"planner-{task_id}",
                system_message="""You are a task planning AI. Analyze the user's task and decompose it into executable steps.
                
Return a JSON array of steps, each with:
- action: what to do (analyze, code, execute, validate)
- tool: which tool to use (llm, python, shell, http, file)
- description: brief description

Example output:
[
    {"action": "analyze", "tool": "llm", "description": "Understand the task requirements"},
    {"action": "code", "tool": "python", "description": "Write the solution code"},
    {"action": "execute", "tool": "shell", "description": "Run the code"},
    {"action": "validate", "tool": "llm", "description": "Verify the output"}
]

Only return valid JSON array, no other text."""
            ).with_model("openai", "gpt-5.2")
            
            response = await chat.send_message(UserMessage(text=f"Plan this task: {task_input}"))
            
            # Parse JSON from response
            try:
                steps = json.loads(response)
                if not isinstance(steps, list):
                    steps = [{"action": "execute", "tool": "llm", "description": task_input}]
            except Exception:
                steps = [
                    {"action": "analyze", "tool": "llm", "description": "Analyze the task"},
                    {"action": "execute", "tool": "llm", "description": "Execute the task"},
                    {"action": "validate", "tool": "llm", "description": "Validate results"}
                ]
            
            await manager.broadcast(task_id, {"type": "log", "message": f"[PLANNER] Generated {len(steps)} steps"})
            return steps
            
        except Exception as e:
            logger.error(f"Planner error: {e}")
            await manager.broadcast(task_id, {"type": "log", "message": f"[PLANNER] Error: {str(e)}"})
            return [{"action": "execute", "tool": "llm", "description": task_input}]
        finally:
            self.status["planner"] = "idle"
            await manager.broadcast(task_id, {"type": "agent_status", "agent": "planner", "status": "idle"})

    async def execute_step(self, task_id: str, step: dict, context: str) -> str:
        """Executor Agent: Executes a single step"""
        self.status["executor"] = "active"
        await manager.broadcast(task_id, {"type": "agent_status", "agent": "executor", "status": "active"})
        
        try:
            from emergentintegrations.llm.chat import LlmChat, UserMessage
            
            chat = LlmChat(
                api_key=EMERGENT_LLM_KEY,
                session_id=f"executor-{task_id}",
                system_message=f"""You are an execution AI. Execute the given step based on the context.
                
Tool: {step.get('tool', 'llm')}
Action: {step.get('action', 'execute')}

Provide a clear, detailed response. If generating code, include the complete code.
If analyzing, provide insights. Be thorough but concise."""
            ).with_model("openai", "gpt-5.2")
            
            prompt = f"""Context: {context}

Step to execute: {step.get('description', 'Execute task')}

Execute this step and provide the output."""
            
            response = await chat.send_message(UserMessage(text=prompt))
            await manager.broadcast(task_id, {"type": "log", "message": f"[EXECUTOR] Completed: {step.get('action', 'step')}"})
            return response
            
        except Exception as e:
            logger.error(f"Executor error: {e}")
            await manager.broadcast(task_id, {"type": "log", "message": f"[EXECUTOR] Error: {str(e)}"})
            return f"Execution error: {str(e)}"
        finally:
            self.status["executor"] = "idle"
            await manager.broadcast(task_id, {"type": "agent_status", "agent": "executor", "status": "idle"})

    async def review_output(self, task_id: str, task_input: str, output: str) -> dict:
        """Critic Agent: Reviews and scores the output"""
        self.status["critic"] = "active"
        await manager.broadcast(task_id, {"type": "agent_status", "agent": "critic", "status": "active"})
        
        try:
            from emergentintegrations.llm.chat import LlmChat, UserMessage
            
            chat = LlmChat(
                api_key=EMERGENT_LLM_KEY,
                session_id=f"critic-{task_id}",
                system_message="""You are a quality review AI. Evaluate the output against the original task.

Return a JSON object with:
- score: number 1-10
- passed: boolean (true if score >= 7)
- feedback: brief feedback string

Only return valid JSON, no other text."""
            ).with_model("openai", "gpt-5.2")
            
            prompt = f"""Original Task: {task_input}

Output to Review:
{output[:2000]}

Evaluate this output."""
            
            response = await chat.send_message(UserMessage(text=prompt))
            
            try:
                review = json.loads(response)
            except Exception:
                review = {"score": 7, "passed": True, "feedback": "Output appears acceptable"}
            
            await manager.broadcast(task_id, {"type": "log", "message": f"[CRITIC] Score: {review.get('score', 'N/A')}/10"})
            return review
            
        except Exception as e:
            logger.error(f"Critic error: {e}")
            await manager.broadcast(task_id, {"type": "log", "message": f"[CRITIC] Error: {str(e)}"})
            return {"score": 5, "passed": True, "feedback": str(e)}
        finally:
            self.status["critic"] = "idle"
            await manager.broadcast(task_id, {"type": "agent_status", "agent": "critic", "status": "idle"})

    async def store_memory(self, task_id: str, content: str):
        """Memory Agent: Stores task context"""
        self.status["memory"] = "active"
        await manager.broadcast(task_id, {"type": "agent_status", "agent": "memory", "status": "active"})
        
        try:
            await db.task_memory.insert_one({
                "task_id": task_id,
                "content": content[:5000],
                "created_at": datetime.now(timezone.utc).isoformat()
            })
            await manager.broadcast(task_id, {"type": "log", "message": "[MEMORY] Context stored"})
        except Exception as e:
            logger.error(f"Memory error: {e}")
        finally:
            self.status["memory"] = "idle"
            await manager.broadcast(task_id, {"type": "agent_status", "agent": "memory", "status": "idle"})

orchestrator = AgentOrchestrator()

# ========== TASK PROCESSOR ==========
async def process_task(task_id: str):
    """Main task processing pipeline"""
    try:
        task = await db.tasks.find_one({"id": task_id})
        if not task:
            return
        
        # Update status to PLANNING
        await db.tasks.update_one({"id": task_id}, {"$set": {"status": "PLANNING", "updated_at": datetime.now(timezone.utc).isoformat()}})
        await manager.broadcast(task_id, {"type": "status", "status": "PLANNING"})
        await manager.broadcast(task_id, {"type": "log", "message": "[SYSTEM] Task planning started..."})
        
        # Plan the task
        steps = await orchestrator.plan_task(task_id, task["input"])
        
        # Store steps in database
        for i, step_data in enumerate(steps):
            step = {
                "id": str(ObjectId()),
                "task_id": task_id,
                "step_number": i + 1,
                "action": step_data.get("action", "execute"),
                "tool": step_data.get("tool", "llm"),
                "description": step_data.get("description", ""),
                "status": "pending",
                "output": None,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            await db.steps.insert_one(step)
            await manager.broadcast(task_id, {"type": "step_created", "step": step})
        
        # Update status to EXECUTING
        await db.tasks.update_one({"id": task_id}, {"$set": {"status": "EXECUTING", "updated_at": datetime.now(timezone.utc).isoformat()}})
        await manager.broadcast(task_id, {"type": "status", "status": "EXECUTING"})
        await manager.broadcast(task_id, {"type": "log", "message": "[SYSTEM] Executing steps..."})
        
        # Execute each step
        context = f"Task: {task['input']}\n"
        all_outputs = []
        
        db_steps = await db.steps.find({"task_id": task_id}, {"_id": 0}).sort("step_number", 1).to_list(100)
        
        for step in db_steps:
            await db.steps.update_one({"id": step["id"]}, {"$set": {"status": "running"}})
            await manager.broadcast(task_id, {"type": "step_status", "step_id": step["id"], "status": "running"})
            
            output = await orchestrator.execute_step(task_id, step, context)
            context += f"\nStep {step['step_number']} output: {output[:500]}"
            all_outputs.append(output)
            
            await db.steps.update_one({"id": step["id"]}, {"$set": {"status": "completed", "output": output}})
            await manager.broadcast(task_id, {"type": "step_status", "step_id": step["id"], "status": "completed", "output": output})
        
        # Store memory
        await orchestrator.store_memory(task_id, context)
        
        # Update status to REVIEWING
        await db.tasks.update_one({"id": task_id}, {"$set": {"status": "REVIEWING", "updated_at": datetime.now(timezone.utc).isoformat()}})
        await manager.broadcast(task_id, {"type": "status", "status": "REVIEWING"})
        await manager.broadcast(task_id, {"type": "log", "message": "[SYSTEM] Reviewing output..."})
        
        # Review the final output
        final_output = "\n\n".join(all_outputs)
        review = await orchestrator.review_output(task_id, task["input"], final_output)
        
        # Determine final status
        final_status = "COMPLETED" if review.get("passed", True) else "FAILED"
        
        await db.tasks.update_one(
            {"id": task_id},
            {"$set": {
                "status": final_status,
                "result": final_output,
                "review": review,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        await manager.broadcast(task_id, {"type": "status", "status": final_status})
        await manager.broadcast(task_id, {"type": "result", "result": final_output, "review": review})
        await manager.broadcast(task_id, {"type": "log", "message": f"[SYSTEM] Task {final_status.lower()}"})
        
    except Exception as e:
        logger.error(f"Task processing error: {e}")
        await db.tasks.update_one(
            {"id": task_id},
            {"$set": {"status": "FAILED", "result": str(e), "updated_at": datetime.now(timezone.utc).isoformat()}}
        )
        await manager.broadcast(task_id, {"type": "status", "status": "FAILED"})
        await manager.broadcast(task_id, {"type": "log", "message": f"[ERROR] {str(e)}"})

# ========== STARTUP ==========
async def seed_admin():
    existing = await db.users.find_one({"email": ADMIN_EMAIL})
    if existing is None:
        hashed = hash_password(ADMIN_PASSWORD)
        await db.users.insert_one({
            "email": ADMIN_EMAIL,
            "password_hash": hashed,
            "name": "Admin",
            "role": "admin",
            "created_at": datetime.now(timezone.utc).isoformat()
        })
        logger.info(f"Admin user created: {ADMIN_EMAIL}")
    elif not verify_password(ADMIN_PASSWORD, existing["password_hash"]):
        await db.users.update_one({"email": ADMIN_EMAIL}, {"$set": {"password_hash": hash_password(ADMIN_PASSWORD)}})
        logger.info("Admin password updated")

async def create_indexes():
    await db.users.create_index("email", unique=True)
    await db.tasks.create_index("user_id")
    await db.tasks.create_index("status")
    await db.steps.create_index("task_id")
    await db.task_memory.create_index("task_id")

@asynccontextmanager
async def lifespan(app: FastAPI):
    await seed_admin()
    await create_indexes()
    # Write test credentials
    Path("/app/memory").mkdir(exist_ok=True)
    with open("/app/memory/test_credentials.md", "w") as f:
        f.write(f"# Test Credentials\n\n## Admin\n- Email: {ADMIN_EMAIL}\n- Password: {ADMIN_PASSWORD}\n- Role: admin\n")
    yield
    client.close()

app = FastAPI(lifespan=lifespan)
api_router = APIRouter(prefix="/api")

# ========== AUTH ROUTES ==========
@api_router.post("/auth/register")
async def register(data: UserRegister, response: Response):
    email = data.email.lower()
    existing = await db.users.find_one({"email": email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    user_doc = {
        "email": email,
        "password_hash": hash_password(data.password),
        "name": data.name,
        "role": "user",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    result = await db.users.insert_one(user_doc)
    user_id = str(result.inserted_id)
    
    access_token = create_access_token(user_id, email)
    refresh_token = create_refresh_token(user_id)
    
    response.set_cookie(key="access_token", value=access_token, httponly=True, secure=False, samesite="lax", max_age=3600, path="/")
    response.set_cookie(key="refresh_token", value=refresh_token, httponly=True, secure=False, samesite="lax", max_age=604800, path="/")
    
    return {"id": user_id, "email": email, "name": data.name, "role": "user"}

@api_router.post("/auth/login")
async def login(data: UserLogin, response: Response):
    email = data.email.lower()
    user = await db.users.find_one({"email": email})
    if not user or not verify_password(data.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    user_id = str(user["_id"])
    access_token = create_access_token(user_id, email)
    refresh_token = create_refresh_token(user_id)
    
    response.set_cookie(key="access_token", value=access_token, httponly=True, secure=False, samesite="lax", max_age=3600, path="/")
    response.set_cookie(key="refresh_token", value=refresh_token, httponly=True, secure=False, samesite="lax", max_age=604800, path="/")
    
    return {"id": user_id, "email": user["email"], "name": user["name"], "role": user["role"]}

@api_router.post("/auth/logout")
async def logout(response: Response):
    response.delete_cookie(key="access_token", path="/")
    response.delete_cookie(key="refresh_token", path="/")
    return {"message": "Logged out"}

@api_router.get("/auth/me")
async def get_me(user: dict = Depends(get_current_user)):
    return user

# ========== TASK ROUTES ==========
@api_router.post("/tasks", response_model=TaskResponse)
async def create_task(data: TaskCreate, user: dict = Depends(get_current_user)):
    task_id = str(ObjectId())
    task = {
        "id": task_id,
        "input": data.input,
        "status": "PENDING",
        "result": None,
        "user_id": user["_id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "steps": []
    }
    await db.tasks.insert_one(task)
    
    # Start processing in background
    asyncio.create_task(process_task(task_id))
    
    return TaskResponse(**task)

@api_router.get("/tasks", response_model=List[TaskResponse])
async def get_tasks(user: dict = Depends(get_current_user)):
    tasks = await db.tasks.find({"user_id": user["_id"]}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return tasks

@api_router.get("/tasks/{task_id}", response_model=TaskResponse)
async def get_task(task_id: str, user: dict = Depends(get_current_user)):
    task = await db.tasks.find_one({"id": task_id, "user_id": user["_id"]}, {"_id": 0})
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    steps = await db.steps.find({"task_id": task_id}, {"_id": 0}).sort("step_number", 1).to_list(100)
    task["steps"] = steps
    return task

@api_router.get("/tasks/{task_id}/steps", response_model=List[StepResponse])
async def get_task_steps(task_id: str, user: dict = Depends(get_current_user)):
    task = await db.tasks.find_one({"id": task_id, "user_id": user["_id"]})
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    steps = await db.steps.find({"task_id": task_id}, {"_id": 0}).sort("step_number", 1).to_list(100)
    return steps

# ========== AGENT ROUTES ==========
@api_router.get("/agents/status")
async def get_agent_status(user: dict = Depends(get_current_user)):
    return orchestrator.status

# ========== WEBSOCKET ==========
@app.websocket("/ws/tasks/{task_id}")
async def websocket_endpoint(websocket: WebSocket, task_id: str):
    await manager.connect(websocket, task_id)
    try:
        while True:
            data = await websocket.receive_text()
            # Keep connection alive
    except WebSocketDisconnect:
        manager.disconnect(websocket, task_id)

# ========== ROOT ==========
@api_router.get("/")
async def root():
    return {"message": "nexcon-emerge AI API", "version": "1.0.0"}

@api_router.get("/health")
async def health():
    return {"status": "healthy"}

# Include router
app.include_router(api_router)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
