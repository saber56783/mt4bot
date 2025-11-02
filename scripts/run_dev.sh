#!/bin/bash
cp .env.example .env
# In a real dev environment, you might mount volumes and enable hot-reloading
docker-compose up --build
