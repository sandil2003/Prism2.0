import { Redis } from "@upstash/redis";

/**
 * Shared Upstash Redis REST client for Next.js server-side routes/actions.
 * Reads UPSTASH_REDIS_REST_URL and UPSTASH_REDIS_REST_TOKEN from the environment.
 */
export const redis = Redis.fromEnv();
