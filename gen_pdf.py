from reportlab.pdfgen import canvas
c = canvas.Canvas("aws_sample.pdf")
c.drawString(100, 750, "AWS Serverless Architecture Guide")
c.drawString(100, 730, "AWS Lambda is a serverless, event-driven compute service that lets you run code without provisioning or managing servers.")
c.drawString(100, 710, "Amazon API Gateway is a fully managed service that makes it easy for developers to create, publish, maintain, monitor, and secure APIs at any scale.")
c.drawString(100, 690, "Amazon DynamoDB is a key-value and document database that delivers single-digit millisecond performance at any scale.")
c.drawString(100, 670, "For a Startup MVP, a common pattern is S3 for frontend, API Gateway + Lambda for backend, and DynamoDB for database.")
c.save()
print("PDF Generated")
