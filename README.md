# Viridian 🌍⚡️

An autonomous, multi-region workload router on AWS for carbon-aware, green computing.

![Viridian Live Demo](Viridian_Demo.mp4)
(if the video doesn't play, please refer to the video file in the repository)

---

### ## The Concept

Inspired by the research paper "A Green Cloud-Based Framework for Energy-Efficient Task Scheduling," this project turns theory into a live, functioning application. Viridian tackles the growing carbon footprint of cloud computing by using real-time data to intelligently and automatically execute computational tasks in the most energy-efficient AWS region available at any given moment.

It is an event-driven, distributed application that demonstrates both **spatial shifting** (choosing the cleanest location) and **temporal shifting** (adapting to the cleanest time) to reduce the environmental impact of cloud workloads.

---

### ## Architecture

The entire system is built on a serverless AWS architecture, making it highly scalable, resilient, and cost-effective. The `CarbonRouter` acts as the central brain, making decisions based on external API data and orchestrating "proof of work" tasks across a global portfolio of AWS regions.

![Viridian Architecture](Viridian_Architecture.png)

![Viridian Dashboard](Viridian_Dashboard.png)

---

### ## Core Technologies

- **Compute:** AWS Lambda
- **API:** Amazon API Gateway
- **Database:** Amazon DynamoDB
- **Storage & Hosting:** Amazon S3 (Static Website Hosting)
- **Orchestration:** Amazon EventBridge Scheduler
- **Security & Permissions:** AWS IAM
- **Language:** Python 3.11
- **Frontend:** HTML, JavaScript, Tailwind CSS

---

### ## Setup & Deployment Guide

This guide outlines the steps to deploy the Viridian router.

#### Prerequisites

1.  An AWS Account.
2.  Multiple API keys from [Electricity Maps](https://www.electricitymaps.com/) (the free tier allows one key per zone per account).
3.  AWS CLI configured locally (for potential future automation).

#### Backend Deployment (AWS Console)

1.  **Create S3 Buckets:** Create one public S3 bucket configured for static website hosting in each target AWS region (e.g., `ap-south-1`, `eu-central-1`, etc.).
2.  **Create DynamoDB Table:** Create a single DynamoDB table named `ExecutionLog` in your primary region with `executionId` (String) as the partition key.
3.  **Create IAM Role:** Create a single IAM role (`CarbonLambdaRole`) that all Lambda functions will use. Attach the `AWSLambdaBasicExecutionRole` policy and an inline policy granting permissions for `lambda:InvokeFunction`, `dynamodb:PutItem/UpdateItem/Scan`, and `s3:PutObject`.
4.  **Deploy Lambda Functions:**
    - Deploy the `worker_lambda.py` code to a new Lambda function (`CarbonWorker`) in each target region, assigning the `CarbonLambdaRole` and setting the `DYNAMODB_TABLE` and `S3_BUCKET_NAME` environment variables for each.
    - Deploy the `log_reader_lambda.py` code to a new Lambda function (`LogReader`) in your primary region, assigning the `CarbonLambdaRole` and setting the `DYNAMODB_TABLE` environment variable.
    - Deploy the `router_lambda.py` code to a new Lambda function (`CarbonRouter`) in your primary region. Attach the `requests` Lambda Layer, assign the `CarbonLambdaRole`, and configure all environment variables for the DynamoDB table, API keys, and worker ARNs.
5.  **Create API Triggers:** Create and configure an open HTTP API Gateway trigger for both the `CarbonRouter` and `LogReader` functions. Enable CORS.
6.  **Create Schedule:** Create an EventBridge schedule to trigger the `CarbonRouter` function on a recurring basis (e.g., every 15 minutes).

#### Frontend Setup (Local)

1.  Clone this repository.
2.  Create a new file named `config.js` in the root directory.
3.  Copy the contents of `config.js.example` and paste them into your new `config.js`.
4.  Populate `config.js` with your own API Gateway and S3 website URLs. This file is included in `.gitignore` and will not be committed.
5.  Open the `index.html` file in your browser to view the dashboard.

---

### ## License

This project is licensed under the MIT License - see the `LICENSE` file for details.
