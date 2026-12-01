from langchain_redis import RedisCache

redis_cache = RedisCache(
    redis_url = 'redis://localhost:6379', 
    ttl = 3600
)