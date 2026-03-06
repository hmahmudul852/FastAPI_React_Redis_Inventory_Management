"""
Payment service package.

Contains the FastAPI app that creates/updates orders stored in Redis (via Redis OM),
and a Redis Streams consumer that marks orders as refunded.
"""

