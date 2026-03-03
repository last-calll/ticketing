import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware # cuz fancy (not really)
from pydantic import BaseModel

app = FastAPI()

origins=[
    "http://localhost:5173" # change to whatever port the frontend is running on
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
