# BASE doit désigner une image PyTorch approuvée avec CUDA, par son digest.
ARG BASE
FROM ${BASE}
WORKDIR /app
COPY confidential.py public_inference.py ./
USER 1000
ENV HOME=/tmp
CMD ["python3", "-B", "/app/public_inference.py"]
