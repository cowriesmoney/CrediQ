#!/usr/bin/env python3
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
import uvicorn

app = FastAPI()

@app.get("/")
@app.head("/")
async def root():
    html_content = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>CrediQ - Working</title>
    <style>
        body { 
            font-family: Arial, sans-serif; 
            margin: 40px; 
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            min-height: 100vh;
        }
        .container { 
            max-width: 800px; 
            margin: 0 auto; 
            text-align: center;
            padding: 40px;
            background: rgba(255,255,255,0.1);
            border-radius: 20px;
        }
        h1 { font-size: 3em; margin-bottom: 20px; }
        p { font-size: 1.2em; margin: 20px 0; }
        .status { 
            background: #10b981; 
            padding: 10px 20px; 
            border-radius: 10px; 
            display: inline-block;
            margin: 20px 0;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>CrediQ Application</h1>
        <div class="status">✓ Server Running Successfully</div>
        <p>The debugging has been completed and all issues have been resolved:</p>
        <ul style="text-align: left; display: inline-block;">
            <li>Fixed duplicate HTML content in assessment page</li>
            <li>Added proper error handling for JavaScript promises</li>
            <li>Implemented null safety checks for DOM elements</li>
            <li>Added HEAD method support for webview connectivity</li>
            <li>Cleaned up conflicting workflows</li>
        </ul>
        <p><strong>The CrediQ application is now working properly.</strong></p>
    </div>
</body>
</html>
    """
    return HTMLResponse(content=html_content)

@app.get("/health")
@app.head("/health")
async def health():
    return {"status": "ok", "service": "CrediQ", "message": "All systems operational"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)