from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional
import uuid
from datetime import datetime, timedelta
from passlib.context import CryptContext
import jwt
from decimal import Decimal
import asyncio

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI(title="Banking App API", version="1.0.0")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Security
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

# JWT Configuration
SECRET_KEY = os.environ.get("SECRET_KEY", "your-secret-key-change-this-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Models
class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    phone: Optional[str] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class User(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: EmailStr
    full_name: str
    phone: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    is_active: bool = True

class Account(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    account_number: str
    balance: float = 1000.0  # Starting balance
    currency: str = "USD"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    is_active: bool = True

class Transaction(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    from_account: Optional[str] = None
    to_account: Optional[str] = None
    amount: float
    transaction_type: str  # transfer, deposit, withdrawal
    description: str
    status: str = "completed"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    reference_id: str = Field(default_factory=lambda: str(uuid.uuid4()))

class TransferRequest(BaseModel):
    to_account_number: str
    amount: float
    description: str

class Token(BaseModel):
    access_token: str
    token_type: str

class UserResponse(BaseModel):
    id: str
    email: str
    full_name: str
    phone: Optional[str]
    created_at: datetime

class AccountResponse(BaseModel):
    id: str
    account_number: str
    balance: float
    currency: str
    created_at: datetime

class TransactionResponse(BaseModel):
    id: str
    from_account: Optional[str] = None
    to_account: Optional[str] = None
    amount: float
    transaction_type: str
    description: str
    status: str
    created_at: datetime
    reference_id: str

# Helper functions
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except jwt.PyJWTError:
        raise credentials_exception
    
    user = await db.users.find_one({"id": user_id})
    if user is None:
        raise credentials_exception
    return user

def generate_account_number():
    return f"{uuid.uuid4().hex[:8].upper()}"

# Authentication Routes
@api_router.post("/auth/register", response_model=Token)
async def register(user_data: UserCreate):
    # Check if user already exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )
    
    # Create user
    hashed_password = get_password_hash(user_data.password)
    user = User(
        email=user_data.email,
        full_name=user_data.full_name,
        phone=user_data.phone
    )
    
    user_doc = user.dict()
    user_doc["password"] = hashed_password
    
    await db.users.insert_one(user_doc)
    
    # Create account for user
    account = Account(
        user_id=user.id,
        account_number=generate_account_number()
    )
    
    await db.accounts.insert_one(account.dict())
    
    # Create access token
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.id}, expires_delta=access_token_expires
    )
    
    return {"access_token": access_token, "token_type": "bearer"}

@api_router.post("/auth/login", response_model=Token)
async def login(user_data: UserLogin):
    user = await db.users.find_one({"email": user_data.email})
    if not user or not verify_password(user_data.password, user["password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user["id"]}, expires_delta=access_token_expires
    )
    
    return {"access_token": access_token, "token_type": "bearer"}

# User Routes
@api_router.get("/user/profile", response_model=UserResponse)
async def get_user_profile(current_user: dict = Depends(get_current_user)):
    return UserResponse(
        id=current_user["id"],
        email=current_user["email"],
        full_name=current_user["full_name"],
        phone=current_user.get("phone"),
        created_at=current_user["created_at"]
    )

# Account Routes
@api_router.get("/account", response_model=AccountResponse)
async def get_account(current_user: dict = Depends(get_current_user)):
    account = await db.accounts.find_one({"user_id": current_user["id"]})
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    
    return AccountResponse(
        id=account["id"],
        account_number=account["account_number"],
        balance=account["balance"],
        currency=account["currency"],
        created_at=account["created_at"]
    )

@api_router.get("/account/balance")
async def get_account_balance(current_user: dict = Depends(get_current_user)):
    account = await db.accounts.find_one({"user_id": current_user["id"]})
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    
    return {"balance": account["balance"], "currency": account["currency"]}

# Transaction Routes
@api_router.post("/transactions/transfer")
async def transfer_money(
    transfer_data: TransferRequest,
    current_user: dict = Depends(get_current_user)
):
    # Get sender's account
    sender_account = await db.accounts.find_one({"user_id": current_user["id"]})
    if not sender_account:
        raise HTTPException(status_code=404, detail="Sender account not found")
    
    # Get receiver's account
    receiver_account = await db.accounts.find_one({"account_number": transfer_data.to_account_number})
    if not receiver_account:
        raise HTTPException(status_code=404, detail="Receiver account not found")
    
    # Check if sender has sufficient balance
    if sender_account["balance"] < transfer_data.amount:
        raise HTTPException(status_code=400, detail="Insufficient balance")
    
    # Check if amount is positive
    if transfer_data.amount <= 0:
        raise HTTPException(status_code=400, detail="Transfer amount must be positive")
    
    # Perform atomic transaction
    async with await client.start_session() as session:
        async with session.start_transaction():
            # Deduct from sender
            await db.accounts.update_one(
                {"id": sender_account["id"]},
                {"$inc": {"balance": -transfer_data.amount}},
                session=session
            )
            
            # Add to receiver
            await db.accounts.update_one(
                {"id": receiver_account["id"]},
                {"$inc": {"balance": transfer_data.amount}},
                session=session
            )
            
            # Record transaction
            transaction = Transaction(
                from_account=sender_account["account_number"],
                to_account=receiver_account["account_number"],
                amount=transfer_data.amount,
                transaction_type="transfer",
                description=transfer_data.description
            )
            
            await db.transactions.insert_one(transaction.dict(), session=session)
    
    return {"message": "Transfer completed successfully", "reference_id": transaction.reference_id}

@api_router.get("/transactions", response_model=List[TransactionResponse])
async def get_transactions(
    limit: int = 50,
    current_user: dict = Depends(get_current_user)
):
    account = await db.accounts.find_one({"user_id": current_user["id"]})
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    
    transactions = await db.transactions.find({
        "$or": [
            {"from_account": account["account_number"]},
            {"to_account": account["account_number"]}
        ]
    }).sort("created_at", -1).limit(limit).to_list(length=limit)
    
    return [TransactionResponse(**transaction) for transaction in transactions]

@api_router.post("/transactions/deposit")
async def deposit_money(
    amount: float,
    description: str = "Deposit",
    current_user: dict = Depends(get_current_user)
):
    account = await db.accounts.find_one({"user_id": current_user["id"]})
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    
    if amount <= 0:
        raise HTTPException(status_code=400, detail="Deposit amount must be positive")
    
    # Update account balance
    await db.accounts.update_one(
        {"id": account["id"]},
        {"$inc": {"balance": amount}}
    )
    
    # Record transaction
    transaction = Transaction(
        to_account=account["account_number"],
        amount=amount,
        transaction_type="deposit",
        description=description
    )
    
    await db.transactions.insert_one(transaction.dict())
    
    return {"message": "Deposit completed successfully", "reference_id": transaction.reference_id}

@api_router.post("/transactions/withdraw")
async def withdraw_money(
    amount: float,
    description: str = "Withdrawal",
    current_user: dict = Depends(get_current_user)
):
    account = await db.accounts.find_one({"user_id": current_user["id"]})
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    
    if amount <= 0:
        raise HTTPException(status_code=400, detail="Withdrawal amount must be positive")
    
    if account["balance"] < amount:
        raise HTTPException(status_code=400, detail="Insufficient balance")
    
    # Update account balance
    await db.accounts.update_one(
        {"id": account["id"]},
        {"$inc": {"balance": -amount}}
    )
    
    # Record transaction
    transaction = Transaction(
        from_account=account["account_number"],
        amount=amount,
        transaction_type="withdrawal",
        description=description
    )
    
    await db.transactions.insert_one(transaction.dict())
    
    return {"message": "Withdrawal completed successfully", "reference_id": transaction.reference_id}

# Health check
@api_router.get("/")
async def root():
    return {"message": "Banking API is running"}

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()