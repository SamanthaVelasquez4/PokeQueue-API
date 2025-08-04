import uvicorn 
import fastapi

app = fastapi.FastAPI()

@app.get("/")
async def root():
    return "Hello word"

@app.get("/version")
async def version():
    return {"version": "0.0.0", "project": "Api Poke Queue Dorian"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)