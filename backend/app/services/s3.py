import boto3
from botocore.exceptions import ClientError
from app.core.config import settings

# Initialize the S3 client using credentials from .env
s3_client = boto3.client(
    "s3",
    aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
    aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
    region_name=settings.AWS_REGION
)

def upload_pdf_to_s3(file_bytes: bytes, filename: str) -> str:
    """
    Uploads a PDF file to S3 and returns the S3 path.
    
    Args:
        file_bytes: The raw PDF file content
        filename: The original filename of the PDF
    
    Returns:
        The S3 key (path) where the file is stored
    """
    # Store files under a 'pdfs/' folder in the bucket
    s3_key = f"pdfs/{filename}"
    
    try:
        s3_client.put_object(
            Bucket=settings.AWS_BUCKET_NAME,
            Key=s3_key,
            Body=file_bytes,
            ContentType="application/pdf"
        )
        return s3_key
    except ClientError as e:
        raise Exception(f"Failed to upload to S3: {str(e)}")


def get_pdf_from_s3(s3_key: str) -> bytes:
    """
    Downloads a PDF from S3 and returns its bytes.
    
    Args:
        s3_key: The S3 path of the file
    
    Returns:
        The raw PDF file content as bytes
    """
    try:
        response = s3_client.get_object(
            Bucket=settings.AWS_BUCKET_NAME,
            Key=s3_key
        )
        return response["Body"].read()
    except ClientError as e:
        raise Exception(f"Failed to download from S3: {str(e)}")


def delete_pdf_from_s3(s3_key: str) -> bool:
    """
    Deletes a PDF from S3.
    
    Args:
        s3_key: The S3 path of the file
    
    Returns:
        True if deleted successfully
    """
    try:
        s3_client.delete_object(
            Bucket=settings.AWS_BUCKET_NAME,
            Key=s3_key
        )
        return True
    except ClientError as e:
        raise Exception(f"Failed to delete from S3: {str(e)}")