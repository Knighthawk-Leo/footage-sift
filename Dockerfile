FROM python:3.13-slim
WORKDIR /build
# Dependencies first, so changing the app does not install them again.
COPY pyproject.toml ./
RUN python -c "import tomllib; print(*tomllib.load(open('pyproject.toml', 'rb'))['project']['dependencies'], sep='\n')" > requirements.txt \
    && pip install --no-cache-dir -r requirements.txt
COPY README.md ./
COPY src ./src
# The server drops from root to whoever owns /data; without a mount that is user 1000.
RUN pip install --no-cache-dir --no-deps . && rm -rf /build/* \
    && python -m cctv_capture.demo /demo && mkdir /data && chown 1000:1000 /data
WORKDIR /
ENV PYTHONUNBUFFERED=1 CCTV_CAPTURE_HOST=0.0.0.0 CCTV_CAPTURE_DATA=/data CCTV_CAPTURE_DEMO=/demo
EXPOSE 7333
CMD ["cctv-capture"]
