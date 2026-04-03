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
import httpx
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr, ConfigDict
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone, timedelta
from contextlib import asynccontextmanager
from copy import deepcopy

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

# GitHub OAuth (to be configured)
GITHUB_CLIENT_ID = os.environ.get("GITHUB_CLIENT_ID", "")
GITHUB_CLIENT_SECRET = os.environ.get("GITHUB_CLIENT_SECRET", "")

# Stripe (to be configured)
STRIPE_API_KEY = os.environ.get("STRIPE_API_KEY", "sk_test_emergent")

# Credit packages (backend-defined for security)
CREDIT_PACKAGES = {
    "starter": {"credits": 50, "price": 5.00, "name": "Starter Pack"},
    "pro": {"credits": 100, "price": 10.00, "name": "Pro Pack"},
    "enterprise": {"credits": 250, "price": 25.00, "name": "Enterprise Pack"}
}

# ========== TEMPLATES ==========
TEMPLATES = {
    "blank": {
        "name": "Blank Project",
        "description": "Start from scratch",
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
        }
    },
    "todo": {
        "name": "Todo App",
        "description": "A simple todo list with add, complete, and delete",
        "files": {
            "App.js": """import React, { useState } from 'react';

export default function App() {
  const [todos, setTodos] = useState([]);
  const [input, setInput] = useState('');

  const addTodo = () => {
    if (input.trim()) {
      setTodos([...todos, { id: Date.now(), text: input, completed: false }]);
      setInput('');
    }
  };

  const toggleTodo = (id) => {
    setTodos(todos.map(t => t.id === id ? { ...t, completed: !t.completed } : t));
  };

  const deleteTodo = (id) => {
    setTodos(todos.filter(t => t.id !== id));
  };

  return (
    <div className="min-h-screen bg-gray-900 text-white p-8">
      <div className="max-w-md mx-auto">
        <h1 className="text-3xl font-bold text-cyan-400 mb-6">Todo App</h1>
        <div className="flex gap-2 mb-4">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyPress={(e) => e.key === 'Enter' && addTodo()}
            placeholder="Add a todo..."
            className="flex-1 bg-gray-800 border border-gray-700 rounded px-4 py-2 focus:border-cyan-400 outline-none"
          />
          <button onClick={addTodo} className="bg-cyan-500 hover:bg-cyan-600 px-4 py-2 rounded">Add</button>
        </div>
        <ul className="space-y-2">
          {todos.map(todo => (
            <li key={todo.id} className="flex items-center gap-3 bg-gray-800 p-3 rounded">
              <input type="checkbox" checked={todo.completed} onChange={() => toggleTodo(todo.id)} className="w-5 h-5" />
              <span className={todo.completed ? 'line-through text-gray-500 flex-1' : 'flex-1'}>{todo.text}</span>
              <button onClick={() => deleteTodo(todo.id)} className="text-red-400 hover:text-red-300">Delete</button>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}"""
        }
    },
    "dashboard": {
        "name": "Dashboard",
        "description": "Analytics dashboard with charts and stats",
        "files": {
            "App.js": """import React from 'react';

export default function App() {
  const stats = [
    { label: 'Total Users', value: '12,345', change: '+12%' },
    { label: 'Revenue', value: '$54,321', change: '+8%' },
    { label: 'Orders', value: '1,234', change: '+23%' },
    { label: 'Conversion', value: '3.2%', change: '+2%' },
  ];

  return (
    <div className="min-h-screen bg-gray-900 text-white p-8">
      <h1 className="text-3xl font-bold text-cyan-400 mb-8">Dashboard</h1>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        {stats.map((stat, i) => (
          <div key={i} className="bg-gray-800 p-6 rounded-lg border border-gray-700">
            <p className="text-gray-400 text-sm">{stat.label}</p>
            <p className="text-2xl font-bold mt-1">{stat.value}</p>
            <p className="text-green-400 text-sm mt-1">{stat.change}</p>
          </div>
        ))}
      </div>
      <div className="bg-gray-800 p-6 rounded-lg border border-gray-700">
        <h2 className="text-xl font-semibold mb-4">Recent Activity</h2>
        <div className="space-y-3">
          {[1,2,3,4,5].map(i => (
            <div key={i} className="flex justify-between items-center py-2 border-b border-gray-700">
              <span>User #{i} completed action</span>
              <span className="text-gray-400 text-sm">{i} min ago</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}"""
        }
    },
    "landing": {
        "name": "Landing Page",
        "description": "Modern landing page with hero and features",
        "files": {
            "App.js": """import React from 'react';

export default function App() {
  return (
    <div className="min-h-screen bg-gray-900 text-white">
      {/* Hero */}
      <div className="container mx-auto px-6 py-20 text-center">
        <h1 className="text-5xl font-bold mb-6 bg-gradient-to-r from-cyan-400 to-blue-500 bg-clip-text text-transparent">
          Build Amazing Products
        </h1>
        <p className="text-xl text-gray-400 mb-8 max-w-2xl mx-auto">
          The fastest way to turn your ideas into reality. Start building today.
        </p>
        <div className="flex gap-4 justify-center">
          <button className="bg-cyan-500 hover:bg-cyan-600 px-8 py-3 rounded-lg font-semibold">Get Started</button>
          <button className="border border-gray-600 hover:border-gray-500 px-8 py-3 rounded-lg">Learn More</button>
        </div>
      </div>
      {/* Features */}
      <div className="container mx-auto px-6 py-20">
        <div className="grid md:grid-cols-3 gap-8">
          {['Fast', 'Secure', 'Scalable'].map((feature, i) => (
            <div key={i} className="bg-gray-800 p-8 rounded-lg text-center">
              <div className="w-12 h-12 bg-cyan-500/20 rounded-lg flex items-center justify-center mx-auto mb-4">
                <span className="text-cyan-400 text-2xl">✓</span>
              </div>
              <h3 className="text-xl font-semibold mb-2">{feature}</h3>
              <p className="text-gray-400">Lorem ipsum dolor sit amet consectetur adipisicing elit.</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}"""
        }
    },
    "calculator": {
        "name": "Calculator",
        "description": "Functional calculator app",
        "files": {
            "App.js": """import React, { useState } from 'react';

export default function App() {
  const [display, setDisplay] = useState('0');
  const [equation, setEquation] = useState('');

  const handleNumber = (num) => {
    setDisplay(display === '0' ? num : display + num);
  };

  const handleOperator = (op) => {
    setEquation(display + ' ' + op + ' ');
    setDisplay('0');
  };

  const calculate = () => {
    try {
      const result = eval(equation + display);
      setDisplay(String(result));
      setEquation('');
    } catch { setDisplay('Error'); }
  };

  const clear = () => { setDisplay('0'); setEquation(''); };

  const Button = ({ children, onClick, className = '' }) => (
    <button onClick={onClick} className={`p-4 text-xl font-semibold rounded ${className}`}>{children}</button>
  );

  return (
    <div className="min-h-screen bg-gray-900 flex items-center justify-center">
      <div className="bg-gray-800 p-6 rounded-2xl w-80">
        <div className="bg-gray-700 p-4 rounded-lg mb-4 text-right">
          <div className="text-gray-400 text-sm h-6">{equation}</div>
          <div className="text-white text-3xl font-bold">{display}</div>
        </div>
        <div className="grid grid-cols-4 gap-2">
          <Button onClick={clear} className="bg-red-500 hover:bg-red-600 col-span-2">Clear</Button>
          <Button onClick={() => handleOperator('/')} className="bg-cyan-500 hover:bg-cyan-600">÷</Button>
          <Button onClick={() => handleOperator('*')} className="bg-cyan-500 hover:bg-cyan-600">×</Button>
          {[7,8,9].map(n => <Button key={n} onClick={() => handleNumber(String(n))} className="bg-gray-600 hover:bg-gray-500">{n}</Button>)}
          <Button onClick={() => handleOperator('-')} className="bg-cyan-500 hover:bg-cyan-600">−</Button>
          {[4,5,6].map(n => <Button key={n} onClick={() => handleNumber(String(n))} className="bg-gray-600 hover:bg-gray-500">{n}</Button>)}
          <Button onClick={() => handleOperator('+')} className="bg-cyan-500 hover:bg-cyan-600">+</Button>
          {[1,2,3].map(n => <Button key={n} onClick={() => handleNumber(String(n))} className="bg-gray-600 hover:bg-gray-500">{n}</Button>)}
          <Button onClick={calculate} className="bg-green-500 hover:bg-green-600 row-span-2">=</Button>
          <Button onClick={() => handleNumber('0')} className="bg-gray-600 hover:bg-gray-500 col-span-2">0</Button>
          <Button onClick={() => handleNumber('.')} className="bg-gray-600 hover:bg-gray-500">.</Button>
        </div>
      </div>
    </div>
  );
}"""
        }
    },
    "chat": {
        "name": "Chat Interface",
        "description": "AI chat interface like ChatGPT",
        "files": {
            "App.js": """import React, { useState } from 'react';

export default function App() {
  const [messages, setMessages] = useState([
    { role: 'assistant', content: 'Hello! How can I help you today?' }
  ]);
  const [input, setInput] = useState('');

  const sendMessage = () => {
    if (!input.trim()) return;
    setMessages([...messages, { role: 'user', content: input }]);
    setInput('');
    // Simulate AI response
    setTimeout(() => {
      setMessages(m => [...m, { role: 'assistant', content: 'This is a simulated AI response. Connect to an LLM API for real responses!' }]);
    }, 1000);
  };

  return (
    <div className="min-h-screen bg-gray-900 flex flex-col">
      <header className="bg-gray-800 p-4 border-b border-gray-700">
        <h1 className="text-xl font-bold text-cyan-400">AI Chat</h1>
      </header>
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.map((msg, i) => (
          <div key={i} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            <div className={`max-w-xl p-4 rounded-lg ${msg.role === 'user' ? 'bg-cyan-600' : 'bg-gray-800'}`}>
              {msg.content}
            </div>
          </div>
        ))}
      </div>
      <div className="p-4 border-t border-gray-700">
        <div className="flex gap-2 max-w-3xl mx-auto">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyPress={(e) => e.key === 'Enter' && sendMessage()}
            placeholder="Type a message..."
            className="flex-1 bg-gray-800 border border-gray-700 rounded-lg px-4 py-3 text-white focus:border-cyan-400 outline-none"
          />
          <button onClick={sendMessage} className="bg-cyan-500 hover:bg-cyan-600 px-6 py-3 rounded-lg">Send</button>
        </div>
      </div>
    </div>
  );
}"""
        }
    },
    "mobile-blank": {
        "name": "Mobile App (React Native)",
        "description": "Start a React Native mobile app",
        "type": "mobile",
        "files": {
            "App.js": """import React from 'react';
import { View, Text, StyleSheet, SafeAreaView } from 'react-native';

export default function App() {
  return (
    <SafeAreaView style={styles.container}>
      <View style={styles.content}>
        <Text style={styles.title}>Welcome to Your Mobile App</Text>
        <Text style={styles.subtitle}>Start building with AI assistance</Text>
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#1a1a2e',
  },
  content: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    padding: 20,
  },
  title: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#00e5ff',
    textAlign: 'center',
  },
  subtitle: {
    fontSize: 16,
    color: '#8b9bb4',
    marginTop: 10,
    textAlign: 'center',
  },
});""",
            "package.json": """{
  "name": "mobile-app",
  "version": "1.0.0",
  "main": "App.js",
  "dependencies": {
    "react": "18.2.0",
    "react-native": "0.72.0"
  }
}"""
        }
    },
    "ecommerce": {
        "name": "E-Commerce Store",
        "description": "Product listing with cart functionality",
        "files": {
            "App.js": """import React, { useState } from 'react';

const products = [
  { id: 1, name: 'Wireless Headphones', price: 99.99, image: '🎧' },
  { id: 2, name: 'Smart Watch', price: 199.99, image: '⌚' },
  { id: 3, name: 'Laptop Stand', price: 49.99, image: '💻' },
  { id: 4, name: 'Mechanical Keyboard', price: 149.99, image: '⌨️' },
];

export default function App() {
  const [cart, setCart] = useState([]);

  const addToCart = (product) => {
    setCart([...cart, product]);
  };

  const removeFromCart = (index) => {
    setCart(cart.filter((_, i) => i !== index));
  };

  const total = cart.reduce((sum, item) => sum + item.price, 0);

  return (
    <div className="min-h-screen bg-gray-900 text-white">
      <header className="bg-gray-800 p-4 flex justify-between items-center">
        <h1 className="text-2xl font-bold text-cyan-400">TechStore</h1>
        <div className="bg-cyan-600 px-4 py-2 rounded">
          Cart: {cart.length} items (${total.toFixed(2)})
        </div>
      </header>
      <main className="container mx-auto p-6">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          {products.map(product => (
            <div key={product.id} className="bg-gray-800 p-6 rounded-lg">
              <div className="text-6xl text-center mb-4">{product.image}</div>
              <h3 className="text-lg font-semibold">{product.name}</h3>
              <p className="text-cyan-400 text-xl mt-2">${product.price}</p>
              <button
                onClick={() => addToCart(product)}
                className="w-full mt-4 bg-cyan-500 hover:bg-cyan-600 py-2 rounded"
              >
                Add to Cart
              </button>
            </div>
          ))}
        </div>
        {cart.length > 0 && (
          <div className="mt-8 bg-gray-800 p-6 rounded-lg">
            <h2 className="text-xl font-bold mb-4">Shopping Cart</h2>
            {cart.map((item, i) => (
              <div key={i} className="flex justify-between items-center py-2 border-b border-gray-700">
                <span>{item.name}</span>
                <div className="flex items-center gap-4">
                  <span>${item.price}</span>
                  <button onClick={() => removeFromCart(i)} className="text-red-400">Remove</button>
                </div>
              </div>
            ))}
            <div className="mt-4 text-right">
              <p className="text-2xl font-bold">Total: ${total.toFixed(2)}</p>
              <button className="mt-2 bg-green-500 hover:bg-green-600 px-6 py-2 rounded">Checkout</button>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}"""
        }
    }
}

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
        "exp": datetime.now(timezone.utc) + timedelta(hours=24),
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
    template: Optional[str] = "blank"

class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    system_prompt: Optional[str] = None

class GenerateRequest(BaseModel):
    prompt: str
    project_id: str

class FileCreate(BaseModel):
    filename: str
    content: Optional[str] = ""

class FileUpdate(BaseModel):
    content: str

class FileRename(BaseModel):
    new_filename: str

class AgentCreate(BaseModel):
    name: str
    description: str
    system_prompt: str
    model: Optional[str] = "gpt-5.2"
    tools: Optional[List[str]] = []

class CreditPurchase(BaseModel):
    amount: int  # in cents

class E2TaskRequest(BaseModel):
    task: str
    project_id: str
    max_iterations: Optional[int] = 5
    enable_thinking: Optional[bool] = True

class MobileAppRequest(BaseModel):
    prompt: str
    project_id: str
    platform: Optional[str] = "react-native"  # react-native or expo

# ========== CODE GENERATOR WITH RETRY ==========
class CodeGenerator:
    """AI-powered code generation engine with retry logic"""
    
    @staticmethod
    async def generate_with_retry(prompt: str, system_prompt: str, max_retries: int = 3) -> str:
        """Generate with retry logic"""
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        
        for attempt in range(max_retries):
            try:
                chat = LlmChat(
                    api_key=EMERGENT_LLM_KEY,
                    session_id=f"codegen-{datetime.now().timestamp()}",
                    system_message=system_prompt
                ).with_model("openai", "gpt-5.2")
                
                response = await chat.send_message(UserMessage(text=prompt))
                return response
            except Exception as e:
                logger.warning(f"Generation attempt {attempt + 1} failed: {e}")
                if attempt == max_retries - 1:
                    raise e
                await asyncio.sleep(2 ** attempt)  # Exponential backoff
        
        return ""
    
    @staticmethod
    async def generate_app(prompt: str, existing_files: Dict[str, str] = None, custom_system_prompt: str = None) -> Dict[str, str]:
        """Generate a complete React app from a prompt"""
        try:
            existing_context = ""
            if existing_files:
                existing_context = "\n\nExisting files in project:\n"
                for filename, content in existing_files.items():
                    existing_context += f"\n--- {filename} ---\n{content[:500]}\n"
            
            system_prompt = custom_system_prompt or """You are an expert React developer. Generate a complete, working React application based on the user's request.

IMPORTANT RULES:
1. Generate ONLY valid JavaScript/JSX code
2. Use Tailwind CSS for styling (it's already configured)
3. Use functional components with hooks
4. Include all necessary imports
5. Make the app visually appealing with modern UI
6. Use dark theme with gray-900 backgrounds by default

OUTPUT FORMAT - Return a JSON object with file paths as keys and code as values:
{
  "App.js": "// Full App.js code here",
  "components/ComponentName.jsx": "// Component code here"
}

ONLY return valid JSON, no other text or explanation."""

            user_prompt = f"""Create a React application for: {prompt}
{existing_context}

Generate the complete code for all necessary files. Return ONLY valid JSON with filenames as keys and code as values."""
            
            response = await CodeGenerator.generate_with_retry(user_prompt, system_prompt)
            
            # Parse the response
            try:
                json_match = re.search(r'\{[\s\S]*\}', response)
                if json_match:
                    files = json.loads(json_match.group())
                else:
                    files = {"App.js": response}
            except json.JSONDecodeError:
                files = {"App.js": response}
            
            return files
            
        except Exception as e:
            logger.error(f"Code generation error: {e}")
            return {
                "App.js": f"""import React from 'react';

export default function App() {{
  return (
    <div className="min-h-screen bg-gray-900 text-white flex items-center justify-center">
      <div className="text-center">
        <h1 className="text-2xl font-bold text-red-500">Generation Error</h1>
        <p className="text-gray-400 mt-2">Failed to generate. Please try again.</p>
        <p className="text-gray-500 text-sm mt-1">Error: {str(e)[:100]}</p>
      </div>
    </div>
  );
}}"""
            }

    @staticmethod
    async def modify_code(prompt: str, files: Dict[str, str], custom_system_prompt: str = None) -> Dict[str, str]:
        """Modify existing code based on a prompt"""
        try:
            files_context = "\n".join([f"--- {name} ---\n{content}" for name, content in files.items()])
            
            system_prompt = custom_system_prompt or """You are an expert React developer. Modify the existing code based on the user's request.

IMPORTANT RULES:
1. Keep existing functionality unless asked to remove it
2. Use Tailwind CSS for styling
3. Return the complete modified files
4. Maintain code quality and best practices

OUTPUT FORMAT - Return a JSON object with file paths as keys and code as values:
{
  "App.js": "// Modified App.js code here"
}

ONLY return valid JSON, no other text."""

            user_prompt = f"""Modify this React application: {prompt}

Current files:
{files_context}

Return the modified files as JSON."""
            
            response = await CodeGenerator.generate_with_retry(user_prompt, system_prompt)
            
            try:
                json_match = re.search(r'\{[\s\S]*\}', response)
                if json_match:
                    modified_files = json.loads(json_match.group())
                    files.update(modified_files)
                    return files
            except json.JSONDecodeError:
                pass
            
            return files
            
        except Exception as e:
            logger.error(f"Code modification error: {e}")
            return files

# ========== E2 AUTONOMOUS AGENT ==========
class E2Agent:
    """E2-style autonomous agent with thinking and multi-step execution"""
    
    @staticmethod
    async def think(task: str, context: str = "") -> dict:
        """Ultra thinking - deep reasoning about the task"""
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        
        system_prompt = """You are an advanced AI reasoning engine. Analyze the task deeply and break it down.

Think step by step:
1. What is the user trying to achieve?
2. What are the sub-tasks needed?
3. What could go wrong?
4. What's the optimal approach?

Return JSON:
{
    "understanding": "Your understanding of the task",
    "subtasks": ["list", "of", "subtasks"],
    "approach": "Your chosen approach",
    "considerations": ["potential", "issues"],
    "confidence": 0.0-1.0
}"""
        
        try:
            chat = LlmChat(
                api_key=EMERGENT_LLM_KEY,
                session_id=f"e2-think-{datetime.now().timestamp()}",
                system_message=system_prompt
            ).with_model("openai", "gpt-5.2")
            
            prompt = f"Task: {task}\n\nContext: {context}\n\nThink deeply about this task."
            response = await chat.send_message(UserMessage(text=prompt))
            
            try:
                json_match = re.search(r'\{[\s\S]*\}', response)
                if json_match:
                    return json.loads(json_match.group())
            except Exception:
                pass
            
            return {"understanding": response, "subtasks": [], "approach": "", "considerations": [], "confidence": 0.5}
        except Exception as e:
            logger.error(f"E2 think error: {e}")
            return {"error": str(e)}
    
    @staticmethod
    async def execute_autonomous(task: str, project_id: str, files: Dict[str, str], max_iterations: int = 5) -> dict:
        """Execute task autonomously with multiple iterations"""
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        
        iterations = []
        current_files = files.copy()
        
        for i in range(max_iterations):
            system_prompt = f"""You are an autonomous AI agent (E2). You are on iteration {i+1}/{max_iterations}.

Current project files:
{json.dumps(list(current_files.keys()))}

Your job:
1. Analyze the current state
2. Determine what needs to be done
3. Generate/modify code to accomplish the task
4. Decide if the task is complete

Return JSON:
{{
    "action": "modify" | "create" | "analyze" | "complete",
    "reasoning": "Why you're taking this action",
    "files": {{"filename": "content"}} if modifying/creating,
    "is_complete": true/false,
    "next_step": "What to do next if not complete"
}}"""
            
            try:
                chat = LlmChat(
                    api_key=EMERGENT_LLM_KEY,
                    session_id=f"e2-exec-{project_id}-{i}",
                    system_message=system_prompt
                ).with_model("openai", "gpt-5.2")
                
                files_context = "\n".join([f"--- {name} ---\n{content[:500]}" for name, content in current_files.items()])
                prompt = f"Task: {task}\n\nCurrent files:\n{files_context}\n\nExecute the next step."
                
                response = await chat.send_message(UserMessage(text=prompt))
                
                try:
                    json_match = re.search(r'\{[\s\S]*\}', response)
                    if json_match:
                        result = json.loads(json_match.group())
                        iterations.append({"iteration": i + 1, "result": result})
                        
                        # Update files if provided
                        if result.get("files"):
                            current_files.update(result["files"])
                        
                        # Check if complete
                        if result.get("is_complete"):
                            break
                except Exception:
                    iterations.append({"iteration": i + 1, "error": "Failed to parse response"})
                    
            except Exception as e:
                iterations.append({"iteration": i + 1, "error": str(e)})
                break
        
        return {
            "iterations": iterations,
            "final_files": current_files,
            "total_iterations": len(iterations)
        }

# ========== MOBILE APP GENERATOR ==========
class MobileAppGenerator:
    """Generate React Native / Expo mobile apps"""
    
    @staticmethod
    async def generate_mobile_app(prompt: str, platform: str = "react-native") -> Dict[str, str]:
        """Generate a mobile app from prompt"""
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        
        system_prompt = f"""You are an expert mobile app developer specializing in {platform}.

Generate a complete, working mobile application based on the user's request.

RULES:
1. Use {platform} with functional components and hooks
2. Include proper styling with StyleSheet or NativeWind
3. Handle navigation if needed (React Navigation)
4. Make it production-ready
5. Include error handling

OUTPUT FORMAT - Return JSON with file paths and code:
{{
    "App.js": "// Main app entry point",
    "screens/HomeScreen.js": "// Home screen component",
    "components/Button.js": "// Reusable components",
    "package.json": "// Dependencies"
}}

Only return valid JSON."""

        try:
            chat = LlmChat(
                api_key=EMERGENT_LLM_KEY,
                session_id=f"mobile-{datetime.now().timestamp()}",
                system_message=system_prompt
            ).with_model("openai", "gpt-5.2")
            
            response = await chat.send_message(UserMessage(text=f"Create a {platform} mobile app: {prompt}"))
            
            try:
                json_match = re.search(r'\{[\s\S]*\}', response)
                if json_match:
                    return json.loads(json_match.group())
            except Exception:
                pass
            
            return {"App.js": response}
            
        except Exception as e:
            logger.error(f"Mobile app generation error: {e}")
            return {"App.js": f"// Error: {str(e)}"}


# ========== PREVIEW RENDERER ==========
def generate_preview_html(files: Dict[str, str], project_id: str) -> str:
    """Generate an HTML page that renders the React app"""
    
    app_code = files.get("App.js", "")
    
    # Strip import/export statements for browser compatibility
    def clean_code(code):
        code = re.sub(r'^import\s+.*?[\'"];?\s*$', '', code, flags=re.MULTILINE)
        code = re.sub(r'export\s+default\s+', '', code)
        code = re.sub(r'export\s+', '', code)
        return code.strip()
    
    app_code = clean_code(app_code)
    
    # Extract additional components
    components_code = ""
    for filename, content in files.items():
        if filename.endswith(".jsx") or (filename.endswith(".js") and filename != "App.js"):
            components_code += clean_code(content) + "\n\n"
    
    custom_css = files.get("styles.css", "")
    
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Preview</title>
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
        const {{ useState, useEffect, useRef, useCallback, useMemo, useContext, createContext }} = React;
        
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
            "credits": 1000,
            "created_at": datetime.now(timezone.utc).isoformat()
        })
        logger.info(f"Admin user created: {ADMIN_EMAIL}")

async def create_indexes():
    await db.users.create_index("email", unique=True)
    await db.projects.create_index("user_id")
    await db.projects.create_index([("user_id", 1), ("created_at", -1)])
    await db.project_versions.create_index([("project_id", 1), ("version", -1)])
    await db.custom_agents.create_index("user_id")
    await db.analytics.create_index([("user_id", 1), ("created_at", -1)])

@asynccontextmanager
async def lifespan(app: FastAPI):
    await seed_admin()
    await create_indexes()
    Path("/app/memory").mkdir(exist_ok=True)
    with open("/app/memory/test_credentials.md", "w") as f:
        f.write(f"# Test Credentials\n\n## Admin\n- Email: {ADMIN_EMAIL}\n- Password: {ADMIN_PASSWORD}\n")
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
        "credits": 100,  # Free credits on signup
        "github_token": None,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    result = await db.users.insert_one(user_doc)
    user_id = str(result.inserted_id)
    
    access_token = create_access_token(user_id, email)
    refresh_token = create_refresh_token(user_id)
    
    response.set_cookie(key="access_token", value=access_token, httponly=True, secure=True, samesite="none", max_age=86400, path="/")
    response.set_cookie(key="refresh_token", value=refresh_token, httponly=True, secure=True, samesite="none", max_age=604800, path="/")
    
    return {"id": user_id, "email": email, "name": data.name, "role": "user", "credits": 100}

@api_router.post("/auth/login")
async def login(data: UserLogin, response: Response):
    email = data.email.lower()
    user = await db.users.find_one({"email": email})
    if not user or not verify_password(data.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    user_id = str(user["_id"])
    access_token = create_access_token(user_id, email)
    refresh_token = create_refresh_token(user_id)
    
    response.set_cookie(key="access_token", value=access_token, httponly=True, secure=True, samesite="none", max_age=86400, path="/")
    response.set_cookie(key="refresh_token", value=refresh_token, httponly=True, secure=True, samesite="none", max_age=604800, path="/")
    
    return {
        "id": user_id, 
        "email": user["email"], 
        "name": user["name"], 
        "role": user["role"],
        "credits": user.get("credits", 0)
    }

@api_router.post("/auth/logout")
async def logout(response: Response):
    response.delete_cookie(key="access_token", path="/")
    response.delete_cookie(key="refresh_token", path="/")
    return {"message": "Logged out"}

@api_router.get("/auth/me")
async def get_me(user: dict = Depends(get_current_user)):
    return user

# ========== TEMPLATES ==========
@api_router.get("/templates")
async def get_templates():
    return [{"id": k, **{kk: vv for kk, vv in v.items() if kk != "files"}} for k, v in TEMPLATES.items()]

# ========== PROJECT ROUTES ==========
@api_router.post("/projects")
async def create_project(data: ProjectCreate, user: dict = Depends(get_current_user)):
    template_files = TEMPLATES.get(data.template, TEMPLATES["blank"])["files"]
    
    project = {
        "id": str(ObjectId()),
        "name": data.name,
        "description": data.description,
        "user_id": user["_id"],
        "files": deepcopy(template_files),
        "system_prompt": "",
        "is_private": False,
        "github_repo": None,
        "current_version": 1,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.projects.insert_one(project)
    
    # Create initial version
    await db.project_versions.insert_one({
        "project_id": project["id"],
        "version": 1,
        "files": deepcopy(template_files),
        "message": "Initial version",
        "created_at": datetime.now(timezone.utc).isoformat()
    })
    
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
    await db.project_versions.delete_many({"project_id": project_id})
    return {"message": "Project deleted"}

# ========== FILE MANAGEMENT ==========
@api_router.post("/projects/{project_id}/files")
async def create_file(project_id: str, data: FileCreate, user: dict = Depends(get_current_user)):
    result = await db.projects.update_one(
        {"id": project_id, "user_id": user["_id"]},
        {
            "$set": {
                f"files.{data.filename}": data.content,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Project not found")
    return {"message": "File created", "filename": data.filename}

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

@api_router.post("/projects/{project_id}/files/{file_path:path}/rename")
async def rename_file(project_id: str, file_path: str, data: FileRename, user: dict = Depends(get_current_user)):
    from urllib.parse import unquote
    file_path = unquote(file_path)
    
    project = await db.projects.find_one({"id": project_id, "user_id": user["_id"]})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    files = project.get("files", {})
    if file_path not in files:
        raise HTTPException(status_code=404, detail=f"File not found: {file_path}")
    
    content = files[file_path]
    await db.projects.update_one(
        {"id": project_id},
        {
            "$unset": {f"files.{file_path}": ""},
            "$set": {
                f"files.{data.new_filename}": content,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )
    return {"message": "File renamed", "new_filename": data.new_filename}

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

# ========== VERSION HISTORY ==========
@api_router.post("/projects/{project_id}/versions")
async def create_version(project_id: str, user: dict = Depends(get_current_user)):
    """Save current state as a new version"""
    project = await db.projects.find_one({"id": project_id, "user_id": user["_id"]})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    new_version = project.get("current_version", 0) + 1
    
    await db.project_versions.insert_one({
        "project_id": project_id,
        "version": new_version,
        "files": deepcopy(project["files"]),
        "message": f"Version {new_version}",
        "created_at": datetime.now(timezone.utc).isoformat()
    })
    
    await db.projects.update_one(
        {"id": project_id},
        {"$set": {"current_version": new_version}}
    )
    
    return {"message": "Version created", "version": new_version}

@api_router.get("/projects/{project_id}/versions")
async def get_versions(project_id: str, user: dict = Depends(get_current_user)):
    """Get version history"""
    project = await db.projects.find_one({"id": project_id, "user_id": user["_id"]})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    versions = await db.project_versions.find(
        {"project_id": project_id},
        {"_id": 0, "files": 0}
    ).sort("version", -1).to_list(50)
    
    return versions

@api_router.post("/projects/{project_id}/versions/{version}/restore")
async def restore_version(project_id: str, version: int, user: dict = Depends(get_current_user)):
    """Restore to a previous version"""
    project = await db.projects.find_one({"id": project_id, "user_id": user["_id"]})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    version_doc = await db.project_versions.find_one({"project_id": project_id, "version": version})
    if not version_doc:
        raise HTTPException(status_code=404, detail="Version not found")
    
    # Save current as new version first
    new_version = project.get("current_version", 0) + 1
    await db.project_versions.insert_one({
        "project_id": project_id,
        "version": new_version,
        "files": deepcopy(project["files"]),
        "message": f"Before restore to v{version}",
        "created_at": datetime.now(timezone.utc).isoformat()
    })
    
    # Restore files
    await db.projects.update_one(
        {"id": project_id},
        {
            "$set": {
                "files": version_doc["files"],
                "current_version": new_version + 1,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )
    
    return {"message": f"Restored to version {version}"}

# ========== CODE GENERATION ==========
@api_router.post("/generate")
async def generate_code(data: GenerateRequest, user: dict = Depends(get_current_user)):
    project = await db.projects.find_one(
        {"id": data.project_id, "user_id": user["_id"]},
        {"_id": 0}
    )
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Check credits
    user_doc = await db.users.find_one({"_id": ObjectId(user["_id"])})
    if user_doc.get("credits", 0) < 1:
        raise HTTPException(status_code=402, detail="Insufficient credits")
    
    existing_files = project.get("files", {})
    custom_prompt = project.get("system_prompt") or None
    
    # Auto-save version before generation
    new_version = project.get("current_version", 0) + 1
    await db.project_versions.insert_one({
        "project_id": data.project_id,
        "version": new_version,
        "files": deepcopy(existing_files),
        "message": f"Before: {data.prompt[:50]}...",
        "created_at": datetime.now(timezone.utc).isoformat()
    })
    
    # Generate
    if existing_files and any(len(content) > 200 for content in existing_files.values()):
        new_files = await CodeGenerator.modify_code(data.prompt, existing_files, custom_prompt)
    else:
        new_files = await CodeGenerator.generate_app(data.prompt, existing_files, custom_prompt)
    
    # Update project
    await db.projects.update_one(
        {"id": data.project_id},
        {
            "$set": {
                "files": new_files,
                "current_version": new_version,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )
    
    # Deduct credit
    await db.users.update_one(
        {"_id": ObjectId(user["_id"])},
        {"$inc": {"credits": -1}}
    )
    
    # Log analytics
    await db.analytics.insert_one({
        "user_id": user["_id"],
        "action": "generate",
        "project_id": data.project_id,
        "prompt_length": len(data.prompt),
        "created_at": datetime.now(timezone.utc).isoformat()
    })
    
    return {"files": new_files, "message": "Code generated successfully", "credits_remaining": user_doc.get("credits", 0) - 1}

# ========== E2 AUTONOMOUS AGENT ==========
@api_router.post("/e2/think")
async def e2_think(task: str, context: str = "", user: dict = Depends(get_current_user)):
    """Ultra thinking - deep reasoning about a task"""
    result = await E2Agent.think(task, context)
    return result

@api_router.post("/e2/execute")
async def e2_execute(data: E2TaskRequest, user: dict = Depends(get_current_user)):
    """Execute task autonomously with E2 agent"""
    project = await db.projects.find_one({"id": data.project_id, "user_id": user["_id"]})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Check credits (E2 costs more)
    user_doc = await db.users.find_one({"_id": ObjectId(user["_id"])})
    credits_needed = data.max_iterations * 2
    if user_doc.get("credits", 0) < credits_needed:
        raise HTTPException(status_code=402, detail=f"Need {credits_needed} credits for E2 execution")
    
    # Execute thinking first if enabled
    thinking_result = None
    if data.enable_thinking:
        thinking_result = await E2Agent.think(data.task, json.dumps(list(project["files"].keys())))
    
    # Execute autonomously
    result = await E2Agent.execute_autonomous(
        data.task, 
        data.project_id, 
        project["files"],
        data.max_iterations
    )
    
    # Update project with final files
    await db.projects.update_one(
        {"id": data.project_id},
        {
            "$set": {
                "files": result["final_files"],
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )
    
    # Deduct credits
    await db.users.update_one(
        {"_id": ObjectId(user["_id"])},
        {"$inc": {"credits": -result["total_iterations"] * 2}}
    )
    
    # Log analytics
    await db.analytics.insert_one({
        "user_id": user["_id"],
        "action": "e2_execute",
        "project_id": data.project_id,
        "iterations": result["total_iterations"],
        "created_at": datetime.now(timezone.utc).isoformat()
    })
    
    return {
        "thinking": thinking_result,
        "execution": result,
        "files": result["final_files"],
        "credits_used": result["total_iterations"] * 2
    }

# ========== MOBILE APP GENERATION ==========
@api_router.post("/generate/mobile")
async def generate_mobile_app(data: MobileAppRequest, user: dict = Depends(get_current_user)):
    """Generate a React Native / Expo mobile app"""
    project = await db.projects.find_one({"id": data.project_id, "user_id": user["_id"]})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Check credits (mobile costs 3)
    user_doc = await db.users.find_one({"_id": ObjectId(user["_id"])})
    if user_doc.get("credits", 0) < 3:
        raise HTTPException(status_code=402, detail="Need 3 credits for mobile app generation")
    
    # Generate mobile app
    files = await MobileAppGenerator.generate_mobile_app(data.prompt, data.platform)
    
    # Update project
    await db.projects.update_one(
        {"id": data.project_id},
        {
            "$set": {
                "files": files,
                "project_type": "mobile",
                "platform": data.platform,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )
    
    # Deduct credits
    await db.users.update_one(
        {"_id": ObjectId(user["_id"])},
        {"$inc": {"credits": -3}}
    )
    
    # Log analytics
    await db.analytics.insert_one({
        "user_id": user["_id"],
        "action": "generate_mobile",
        "project_id": data.project_id,
        "platform": data.platform,
        "created_at": datetime.now(timezone.utc).isoformat()
    })
    
    return {"files": files, "platform": data.platform, "credits_used": 3}

# ========== PREVIEW ==========
@api_router.get("/preview/{project_id}", response_class=HTMLResponse)
async def get_preview(project_id: str):
    project = await db.projects.find_one({"id": project_id}, {"_id": 0})
    if not project:
        return HTMLResponse(content="<h1>Project not found</h1>", status_code=404)
    
    files = project.get("files", {})
    html = generate_preview_html(files, project_id)
    return HTMLResponse(content=html)

# ========== CUSTOM AGENTS ==========
@api_router.post("/agents")
async def create_agent(data: AgentCreate, user: dict = Depends(get_current_user)):
    agent = {
        "id": str(ObjectId()),
        "user_id": user["_id"],
        "name": data.name,
        "description": data.description,
        "system_prompt": data.system_prompt,
        "model": data.model,
        "tools": data.tools,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.custom_agents.insert_one(agent)
    agent.pop("_id", None)
    return agent

@api_router.get("/agents")
async def get_agents(user: dict = Depends(get_current_user)):
    agents = await db.custom_agents.find(
        {"user_id": user["_id"]},
        {"_id": 0}
    ).to_list(50)
    return agents

@api_router.delete("/agents/{agent_id}")
async def delete_agent(agent_id: str, user: dict = Depends(get_current_user)):
    result = await db.custom_agents.delete_one({"id": agent_id, "user_id": user["_id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Agent not found")
    return {"message": "Agent deleted"}

# ========== ANALYTICS ==========
@api_router.get("/analytics")
async def get_analytics(user: dict = Depends(get_current_user)):
    # Get last 30 days
    thirty_days_ago = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
    
    pipeline = [
        {"$match": {"user_id": user["_id"], "created_at": {"$gte": thirty_days_ago}}},
        {"$group": {
            "_id": {"$substr": ["$created_at", 0, 10]},
            "generations": {"$sum": 1}
        }},
        {"$sort": {"_id": 1}}
    ]
    
    daily_stats = await db.analytics.aggregate(pipeline).to_list(30)
    
    total_projects = await db.projects.count_documents({"user_id": user["_id"]})
    total_generations = await db.analytics.count_documents({"user_id": user["_id"], "action": "generate"})
    
    return {
        "total_projects": total_projects,
        "total_generations": total_generations,
        "daily_stats": daily_stats
    }

# ========== CREDITS ==========
@api_router.get("/credits")
async def get_credits(user: dict = Depends(get_current_user)):
    user_doc = await db.users.find_one({"_id": ObjectId(user["_id"])})
    return {"credits": user_doc.get("credits", 0)}

@api_router.get("/credits/packages")
async def get_credit_packages():
    """Get available credit packages"""
    return [{"id": k, **v} for k, v in CREDIT_PACKAGES.items()]

@api_router.post("/credits/checkout")
async def create_checkout_session(request: Request, package_id: str, origin_url: str, user: dict = Depends(get_current_user)):
    """Create Stripe checkout session for credit purchase"""
    if package_id not in CREDIT_PACKAGES:
        raise HTTPException(status_code=400, detail="Invalid package")
    
    package = CREDIT_PACKAGES[package_id]
    
    try:
        from emergentintegrations.payments.stripe.checkout import StripeCheckout, CheckoutSessionRequest
        
        success_url = f"{origin_url}/credits/success?session_id={{CHECKOUT_SESSION_ID}}"
        cancel_url = f"{origin_url}/"
        
        webhook_url = f"{str(request.base_url)}api/webhook/stripe"
        stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url=webhook_url)
        
        checkout_request = CheckoutSessionRequest(
            amount=package["price"],
            currency="usd",
            success_url=success_url,
            cancel_url=cancel_url,
            metadata={
                "user_id": user["_id"],
                "package_id": package_id,
                "credits": str(package["credits"])
            }
        )
        
        session = await stripe_checkout.create_checkout_session(checkout_request)
        
        # Record transaction
        await db.payment_transactions.insert_one({
            "session_id": session.session_id,
            "user_id": user["_id"],
            "package_id": package_id,
            "amount": package["price"],
            "currency": "usd",
            "credits": package["credits"],
            "payment_status": "pending",
            "created_at": datetime.now(timezone.utc).isoformat()
        })
        
        return {"url": session.url, "session_id": session.session_id}
        
    except Exception as e:
        logger.error(f"Stripe checkout error: {e}")
        raise HTTPException(status_code=500, detail="Failed to create checkout session")

@api_router.get("/credits/status/{session_id}")
async def get_checkout_status(session_id: str, user: dict = Depends(get_current_user)):
    """Check payment status and add credits if successful"""
    try:
        from emergentintegrations.payments.stripe.checkout import StripeCheckout
        
        stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url="")
        status = await stripe_checkout.get_checkout_status(session_id)
        
        # Check if already processed
        transaction = await db.payment_transactions.find_one({"session_id": session_id})
        if not transaction:
            raise HTTPException(status_code=404, detail="Transaction not found")
        
        if transaction.get("payment_status") == "completed":
            return {"status": "completed", "message": "Credits already added"}
        
        if status.payment_status == "paid":
            # Add credits to user
            credits = int(transaction["credits"])
            await db.users.update_one(
                {"_id": ObjectId(transaction["user_id"])},
                {"$inc": {"credits": credits}}
            )
            
            # Update transaction
            await db.payment_transactions.update_one(
                {"session_id": session_id},
                {"$set": {"payment_status": "completed", "completed_at": datetime.now(timezone.utc).isoformat()}}
            )
            
            return {"status": "completed", "credits_added": credits}
        
        return {"status": status.status, "payment_status": status.payment_status}
        
    except Exception as e:
        logger.error(f"Checkout status error: {e}")
        raise HTTPException(status_code=500, detail="Failed to check status")

@api_router.post("/webhook/stripe")
async def stripe_webhook(request: Request):
    """Handle Stripe webhooks"""
    try:
        from emergentintegrations.payments.stripe.checkout import StripeCheckout
        
        body = await request.body()
        signature = request.headers.get("Stripe-Signature")
        
        stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url="")
        webhook_response = await stripe_checkout.handle_webhook(body, signature)
        
        if webhook_response.payment_status == "paid":
            transaction = await db.payment_transactions.find_one({"session_id": webhook_response.session_id})
            if transaction and transaction.get("payment_status") != "completed":
                credits = int(transaction["credits"])
                await db.users.update_one(
                    {"_id": ObjectId(transaction["user_id"])},
                    {"$inc": {"credits": credits}}
                )
                await db.payment_transactions.update_one(
                    {"session_id": webhook_response.session_id},
                    {"$set": {"payment_status": "completed"}}
                )
        
        return {"status": "ok"}
        
    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return {"status": "error"}

# Legacy endpoint for backwards compatibility
@api_router.post("/credits/purchase")
async def purchase_credits_legacy(data: CreditPurchase, user: dict = Depends(get_current_user)):
    credits_to_add = data.amount // 10
    await db.users.update_one(
        {"_id": ObjectId(user["_id"])},
        {"$inc": {"credits": credits_to_add}}
    )
    return {"message": f"Added {credits_to_add} credits", "credits_added": credits_to_add}

# ========== GITHUB INTEGRATION ==========
@api_router.get("/github/auth-url")
async def get_github_auth_url(user: dict = Depends(get_current_user)):
    if not GITHUB_CLIENT_ID:
        raise HTTPException(status_code=503, detail="GitHub integration not configured")
    
    state = secrets.token_hex(16)
    # Store state for verification
    await db.github_states.insert_one({
        "state": state,
        "user_id": user["_id"],
        "created_at": datetime.now(timezone.utc).isoformat()
    })
    
    return {
        "url": f"https://github.com/login/oauth/authorize?client_id={GITHUB_CLIENT_ID}&scope=repo&state={state}"
    }

@api_router.post("/github/callback")
async def github_callback(code: str, state: str, user: dict = Depends(get_current_user)):
    # Verify state
    state_doc = await db.github_states.find_one({"state": state, "user_id": user["_id"]})
    if not state_doc:
        raise HTTPException(status_code=400, detail="Invalid state")
    
    # Exchange code for token
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "https://github.com/login/oauth/access_token",
            data={
                "client_id": GITHUB_CLIENT_ID,
                "client_secret": GITHUB_CLIENT_SECRET,
                "code": code
            },
            headers={"Accept": "application/json"}
        )
        data = response.json()
    
    if "access_token" not in data:
        raise HTTPException(status_code=400, detail="Failed to get access token")
    
    # Save token
    await db.users.update_one(
        {"_id": ObjectId(user["_id"])},
        {"$set": {"github_token": data["access_token"]}}
    )
    
    # Cleanup state
    await db.github_states.delete_one({"state": state})
    
    return {"message": "GitHub connected"}

@api_router.post("/projects/{project_id}/github/push")
async def push_to_github(project_id: str, repo_name: str, user: dict = Depends(get_current_user)):
    user_doc = await db.users.find_one({"_id": ObjectId(user["_id"])})
    if not user_doc.get("github_token"):
        raise HTTPException(status_code=400, detail="GitHub not connected")
    
    project = await db.projects.find_one({"id": project_id, "user_id": user["_id"]})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # This would use the GitHub API to create/update repo
    # For now, return placeholder
    return {"message": "GitHub push would happen here", "repo": repo_name}

# ========== FORK ==========
@api_router.post("/projects/{project_id}/fork")
async def fork_project(project_id: str, user: dict = Depends(get_current_user)):
    project = await db.projects.find_one({"id": project_id})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Create forked project
    forked = {
        "id": str(ObjectId()),
        "name": f"{project['name']} (Fork)",
        "description": project.get("description", ""),
        "user_id": user["_id"],
        "files": deepcopy(project["files"]),
        "system_prompt": project.get("system_prompt", ""),
        "is_private": False,
        "forked_from": project_id,
        "current_version": 1,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.projects.insert_one(forked)
    forked.pop("_id", None)
    
    return forked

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
