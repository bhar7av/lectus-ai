# Lectus AI

Lectus AI is an AI-powered learning platform designed to help students
understand, analyze, and interact with their academic content using
large language models and retrieval-augmented generation.

## Overview

Lectus AI enables users to provide academic material and interact with it
through an intelligent question-answering interface. The system processes
user-provided content, retrieves relevant information, and generates
context-aware responses using an LLM.

The project focuses on building a practical AI application around document
processing, semantic retrieval, and language-model-based generation rather
than a simple conversational chatbot.

## Key Features

- Document ingestion and processing
- Retrieval-augmented question answering
- Context-aware AI responses
- Semantic search over uploaded content
- Persistent user data and conversation state
- REST API-based backend architecture
- Modular AI processing pipeline
- Configurable LLM and embedding components

## Architecture

```text
                    User
                      |
                      v
                Web Interface
                      |
                      v
                 Backend API
                      |
             +--------+--------+
             |                 |
             v                 v
       Document Pipeline    Query Pipeline
             |                 |
             v                 v
       Text Extraction     Query Processing
             |                 |
             v                 v
        Embeddings       Semantic Retrieval
             |                 |
             +--------+--------+
                      |
                      v
                 Context Builder
                      |
                      v
                 LLM Inference
                      |
                      v
                 Generated Response
