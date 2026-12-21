FROM python:3.12-slim
WORKDIR /srv/sehatsaathi
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
EXPOSE 8000 8501
CMD ["sh", "-c", "uvicorn app.api:app --host 0.0.0.0 --port 8000 & streamlit run app/ui.py --server.address 0.0.0.0 --server.port 8501"]
