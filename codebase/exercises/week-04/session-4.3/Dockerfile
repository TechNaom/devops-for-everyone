# billing-api -- Dockerfile as it currently exists in the repo.
# It builds and it runs. It also has several real, distinct security
# problems this exercise asks you to find and fix -- see README.md.

FROM ubuntu:18.04

RUN apt-get update && apt-get install -y \
    python3 \
    python3-pip \
    curl \
    wget \
    vim \
    git

WORKDIR /app

COPY . .

ENV DB_PASSWORD=REPLACE_ME_NOT_A_REAL_SECRET_1234

RUN pip3 install -r requirements.txt

EXPOSE 5000

CMD ["python3", "app.py"]
