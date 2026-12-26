FROM python:3.12-slim
WORKDIR /lab
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --chmod=644 app.py verify.py hotel_router.py ./
USER 65534
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
