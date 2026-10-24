from fastapi import FastAPI

app = FastAPI()

@app.get("/add")
def add_numbers(a: int, b: int) -> dict[str, int]:
   
    
    return {"sum": a + b}
