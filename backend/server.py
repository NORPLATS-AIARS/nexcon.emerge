from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, APIRouter, HTTPException, Request, Response, Depends, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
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
import re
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

class ProjectCreate(BaseModel):
    name: str
    description: Optional[str] = ""

class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None

class GenerateRequest(BaseModel):
    prompt: str
    project_id: str

class FileUpdate(BaseModel):
    content: str

# ========== CODE GENERATOR ==========
class CodeGenerator:
    """AI-powered code generation engine"""
    
    @staticmethod
    async def generate_app(prompt: str, existing_files: Dict[str, str] = None) -> Dict[str, str]:
        """Generate a complete React app from a prompt"""
        try:
            from emergentintegrations.llm.chat import LlmChat, UserMessage
            
            existing_context = ""
            if existing_files:
                existing_context = "\n\nExisting files in project:\n"
                for filename, content in existing_files.items():
                    existing_context += f"\n--- {filename} ---\n{content[:1000]}\n"
            
            system_prompt = """You are an expert React developer. Generate a complete, working React application based on the user's request.

IMPORTANT RULES:
1. Generate ONLY valid JavaScript/JSX code
2. Use Tailwind CSS for styling (it's already configured)
3. Use functional components with hooks
4. Include all necessary imports
5. Make the app visually appealing with modern UI

OUTPUT FORMAT - Return a JSON object with file paths as keys and code as values:
{
  "App.js": "// Full App.js code here",
  "components/ComponentName.jsx": "// Component code here",
  "styles.css": "/* Additional CSS if needed */"
}

ONLY return valid JSON, no other text or explanation."""

            chat = LlmChat(
                api_key=EMERGENT_LLM_KEY,
                session_id=f"codegen-{datetime.now().timestamp()}",
                system_message=system_prompt
            ).with_model("openai", "gpt-5.2")
            
            user_prompt = f"""Create a React application for: {prompt}
{existing_context}

Generate the complete code for all necessary files. Return ONLY valid JSON with filenames as keys and code as values."""
            
            response = await chat.send_message(UserMessage(text=user_prompt))
            
            # Parse the response - try to extract JSON
            try:
                # Try to find JSON in the response
                json_match = re.search(r'\{[\s\S]*\}', response)
                if json_match:
                    files = json.loads(json_match.group())
                else:
                    # Fallback: wrap response in App.js
                    files = {"App.js": response}
            except json.JSONDecodeError:
                # If JSON parsing fails, treat entire response as App.js
                files = {"App.js": response}
            
            return files
            
        except Exception as e:
            logger.error(f"Code generation error: {e}")
            # Return a basic error app
            return {
                "App.js": f"""import React from 'react';

export default function App() {{
  return (
    <div className="min-h-screen bg-gray-900 text-white flex items-center justify-center">
      <div className="text-center">
        <h1 className="text-2xl font-bold text-red-500">Generation Error</h1>
        <p className="text-gray-400 mt-2">Failed to generate app: {str(e)[:100]}</p>
      </div>
    </div>
  );
}}"""
            }

    @staticmethod
    async def modify_code(prompt: str, files: Dict[str, str]) -> Dict[str, str]:
        """Modify existing code based on a prompt"""
        try:
            from emergentintegrations.llm.chat import LlmChat, UserMessage
            
            files_context = "\n".join([f"--- {name} ---\n{content}" for name, content in files.items()])
            
            system_prompt = """You are an expert React developer. Modify the existing code based on the user's request.

IMPORTANT RULES:
1. Keep existing functionality unless asked to remove it
2. Use Tailwind CSS for styling
3. Return the complete modified files
4. Maintain code quality and best practices

OUTPUT FORMAT - Return a JSON object with file paths as keys and code as values:
{
  "App.js": "// Modified App.js code here",
  "components/NewComponent.jsx": "// New or modified component"
}

ONLY return valid JSON, no other text."""

            chat = LlmChat(
                api_key=EMERGENT_LLM_KEY,
                session_id=f"codemod-{datetime.now().timestamp()}",
                system_message=system_prompt
            ).with_model("openai", "gpt-5.2")
            
            user_prompt = f"""Modify this React application: {prompt}

Current files:
{files_context}

Return the modified files as JSON."""
            
            response = await chat.send_message(UserMessage(text=user_prompt))
            
            try:
                json_match = re.search(r'\{[\s\S]*\}', response)
                if json_match:
                    modified_files = json.loads(json_match.group())
                    # Merge with existing files
                    files.update(modified_files)
                    return files
            except json.JSONDecodeError:
                pass
            
            return files
            
        except Exception as e:
            logger.error(f"Code modification error: {e}")
            return files

# ========== PREVIEW RENDERER ==========
def generate_preview_html(files: Dict[str, str], project_id: str) -> str:
    """Generate an HTML page that renders the React app"""
    
    app_code = files.get("App.js", "")
    
    # Strip import/export statements for browser compatibility
    def clean_code(code):
        # Remove import statements
        code = re.sub(r'^import\s+.*?[\'"];?\s*$', '', code, flags=re.MULTILINE)
        # Remove export default/export statements but keep the function
        code = re.sub(r'export\s+default\s+', '', code)
        code = re.sub(r'export\s+', '', code)
        return code.strip()
    
    app_code = clean_code(app_code)
    
    # Extract additional components
    components_code = ""
    for filename, content in files.items():
        if filename.endswith(".jsx") or (filename.endswith(".js") and filename != "App.js"):
            components_code += clean_code(content) + "\n\n"
    
    # Get custom CSS
    custom_css = files.get("styles.css", "")
    
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Preview - {project_id}</title>
    <script src="https://unpkg.com/react@18/umd/react.development.js"></script>
    <script src="https://unpkg.com/react-dom@18/umd/react-dom.development.js"></script>
    <script src="https://unpkg.com/@babel/standalone/babel.min.js"></script>
    <script src="https://cdn.tailwindcss.com"></script>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
    <style>
        body {{ font-family: 'Inter', sans-serif; margin: 0; padding: 0; }}
        {custom_css}
    </style>
</head>
<body>
    <div id="root"></div>
    <script type="text/babel">
        const {{ useState, useEffect, useRef, useCallback, useMemo }} = React;
        
        {components_code}
        
        {app_code}
        
        const root = ReactDOM.createRoot(document.getElementById('root'));
        root.render(<App />);
    </script>
</body>
</html>"""
    
    return html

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

async def create_indexes():
    await db.users.create_index("email", unique=True)
    await db.projects.create_index("user_id")
    await db.projects.create_index([("user_id", 1), ("created_at", -1)])

@asynccontextmanager
async def lifespan(app: FastAPI):
    await seed_admin()
    await create_indexes()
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
    
    response.set_cookie(key="access_token", value=access_token, httponly=True, secure=True, samesite="none", max_age=3600, path="/")
    response.set_cookie(key="refresh_token", value=refresh_token, httponly=True, secure=True, samesite="none", max_age=604800, path="/")
    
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
    
    response.set_cookie(key="access_token", value=access_token, httponly=True, secure=True, samesite="none", max_age=3600, path="/")
    response.set_cookie(key="refresh_token", value=refresh_token, httponly=True, secure=True, samesite="none", max_age=604800, path="/")
    
    return {"id": user_id, "email": user["email"], "name": user["name"], "role": user["role"]}

@api_router.post("/auth/logout")
async def logout(response: Response):
    response.delete_cookie(key="access_token", path="/")
    response.delete_cookie(key="refresh_token", path="/")
    return {"message": "Logged out"}

@api_router.get("/auth/me")
async def get_me(user: dict = Depends(get_current_user)):
    return user

# ========== PROJECT ROUTES ==========
@api_router.post("/projects")
async def create_project(data: ProjectCreate, user: dict = Depends(get_current_user)):
    project = {
        "id": str(ObjectId()),
        "name": data.name,
        "description": data.description,
        "user_id": user["_id"],
        "files": {
            "App.js": """import React from 'react';

export default function App() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 text-white flex items-center justify-center">
      <div className="text-center space-y-4">
        <h1 className="text-4xl font-bold bg-gradient-to-r from-cyan-400 to-blue-500 bg-clip-text text-transparent">
          Welcome to Your App
        </h1>
        <p className="text-gray-400">Start building by typing a prompt below</p>
      </div>
    </div>
  );
}"""
        },
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.projects.insert_one(project)
    project.pop("_id", None)
    return project

@api_router.get("/projects")
async def get_projects(user: dict = Depends(get_current_user)):
    projects = await db.projects.find(
        {"user_id": user["_id"]}, 
        {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    return projects

@api_router.get("/projects/{project_id}")
async def get_project(project_id: str, user: dict = Depends(get_current_user)):
    project = await db.projects.find_one(
        {"id": project_id, "user_id": user["_id"]},
        {"_id": 0}
    )
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project

@api_router.put("/projects/{project_id}")
async def update_project(project_id: str, data: ProjectUpdate, user: dict = Depends(get_current_user)):
    update_data = {k: v for k, v in data.model_dump().items() if v is not None}
    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    result = await db.projects.update_one(
        {"id": project_id, "user_id": user["_id"]},
        {"$set": update_data}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Project not found")
    
    return await get_project(project_id, user)

@api_router.delete("/projects/{project_id}")
async def delete_project(project_id: str, user: dict = Depends(get_current_user)):
    result = await db.projects.delete_one({"id": project_id, "user_id": user["_id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Project not found")
    return {"message": "Project deleted"}

# ========== FILE ROUTES ==========
@api_router.put("/projects/{project_id}/files/{file_path:path}")
async def update_file(project_id: str, file_path: str, data: FileUpdate, user: dict = Depends(get_current_user)):
    result = await db.projects.update_one(
        {"id": project_id, "user_id": user["_id"]},
        {
            "$set": {
                f"files.{file_path}": data.content,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Project not found")
    return {"message": "File updated"}

@api_router.delete("/projects/{project_id}/files/{file_path:path}")
async def delete_file(project_id: str, file_path: str, user: dict = Depends(get_current_user)):
    result = await db.projects.update_one(
        {"id": project_id, "user_id": user["_id"]},
        {
            "$unset": {f"files.{file_path}": ""},
            "$set": {"updated_at": datetime.now(timezone.utc).isoformat()}
        }
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Project not found")
    return {"message": "File deleted"}

# ========== CODE GENERATION ROUTES ==========
@api_router.post("/generate")
async def generate_code(data: GenerateRequest, user: dict = Depends(get_current_user)):
    project = await db.projects.find_one(
        {"id": data.project_id, "user_id": user["_id"]},
        {"_id": 0}
    )
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    existing_files = project.get("files", {})
    
    # Check if this is a modification or new generation
    if existing_files and any(len(content) > 200 for content in existing_files.values()):
        # Modify existing code
        new_files = await CodeGenerator.modify_code(data.prompt, existing_files)
    else:
        # Generate new app
        new_files = await CodeGenerator.generate_app(data.prompt, existing_files)
    
    # Update project with new files
    await db.projects.update_one(
        {"id": data.project_id},
        {
            "$set": {
                "files": new_files,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )
    
    return {"files": new_files, "message": "Code generated successfully"}

# ========== PREVIEW ROUTE ==========
@api_router.get("/preview/{project_id}", response_class=HTMLResponse)
async def get_preview(project_id: str):
    project = await db.projects.find_one({"id": project_id}, {"_id": 0})
    if not project:
        return HTMLResponse(content="<h1>Project not found</h1>", status_code=404)
    
    files = project.get("files", {})
    html = generate_preview_html(files, project_id)
    return HTMLResponse(content=html)

# ========== ROOT ==========
@api_router.get("/")
async def root():
    return {"message": "nexcon-emerge AI API", "version": "2.0.0"}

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
