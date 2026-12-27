FROM ghcr.io/avsaditya9686/tenderpilot-demo@sha256:3416905b5615f54163524c8ef4d8f6ca49f2b3cdfcc4305622105410289313eb
WORKDIR /app
COPY public_demo.py /app/public_demo.py
USER 10001:10001
CMD ["sh","-ec","exec uvicorn public_demo:app --host 0.0.0.0 --port ${PORT:-8000} --no-access-log"]
