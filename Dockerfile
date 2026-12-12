FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends iputils-ping && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN rm -f bank.db && mkdir -p /opt/nebulabank-ops \
 && printf 'DB_ROOT_PASSWORD=NbVault!r00t_2026\nSWIFT_API_KEY=sk_live_nebula_9f8e7d6c5b4a\nSSH_DEPLOY_KEY=AAAAB3NzaC1yc2E-nebula-deploy\n' > /opt/nebulabank-ops/.env.production
ENV HOST=0.0.0.0 PORT=5000
EXPOSE 5000
CMD ["python", "app.py"]
