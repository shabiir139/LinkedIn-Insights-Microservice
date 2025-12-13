"""
Storage service for uploading images to cloud storage
Supports AWS S3 (can be extended for GCS)
"""
import logging
import asyncio
from typing import Optional
import boto3
from botocore.exceptions import ClientError
import httpx
from io import BytesIO
from config import settings

logger = logging.getLogger(__name__)


class StorageService:
    """
    Cloud storage service for profile pictures and media
    """
    
    def __init__(self):
        self.s3_client = None
        self.bucket_name = settings.s3_bucket_name
        self._initialize_s3()
    
    def _initialize_s3(self):
        """Initialize S3 client if credentials are available"""
        if settings.aws_access_key_id and settings.aws_secret_access_key:
            try:
                self.s3_client = boto3.client(
                    's3',
                    aws_access_key_id=settings.aws_access_key_id,
                    aws_secret_access_key=settings.aws_secret_access_key,
                    region_name=settings.aws_region
                )
                logger.info("S3 client initialized successfully")
            except Exception as e:
                logger.warning(f"Failed to initialize S3 client: {e}")
                self.s3_client = None
        else:
            logger.info("S3 credentials not provided, storage service disabled")
    
    async def upload_from_url(self, url: str, object_key: str) -> Optional[str]:
        """
        Download image from URL and upload to S3
        
        Args:
            url: Source URL of the image
            object_key: S3 object key (path in bucket)
            
        Returns:
            S3 URL of uploaded image or original URL if upload fails
        """
        if not self.s3_client or not url:
            return url
        
        try:
            # Download image from URL
            async with httpx.AsyncClient() as client:
                response = await client.get(url, timeout=10.0)
                response.raise_for_status()
                image_data = response.content
            
            # Upload to S3
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None,
                self._upload_to_s3,
                image_data,
                object_key
            )
            
            # Generate S3 URL
            s3_url = f"https://{self.bucket_name}.s3.{settings.aws_region}.amazonaws.com/{object_key}"
            logger.info(f"Successfully uploaded image to S3: {object_key}")
            return s3_url
            
        except Exception as e:
            logger.error(f"Error uploading to S3: {e}")
            return url  # Return original URL on failure
    
    def _upload_to_s3(self, data: bytes, object_key: str):
        """Upload data to S3 bucket (sync method)"""
        try:
            self.s3_client.put_object(
                Bucket=self.bucket_name,
                Key=object_key,
                Body=data,
                ContentType='image/jpeg'
            )
        except ClientError as e:
            logger.error(f"S3 upload failed: {e}")
            raise
    
    async def delete_object(self, object_key: str):
        """
        Delete object from S3
        
        Args:
            object_key: S3 object key to delete
        """
        if not self.s3_client:
            return
        
        try:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None,
                self.s3_client.delete_object,
                {'Bucket': self.bucket_name, 'Key': object_key}
            )
            logger.info(f"Deleted S3 object: {object_key}")
        except Exception as e:
            logger.error(f"Error deleting from S3: {e}")


# Global storage instance
storage_service = StorageService()
