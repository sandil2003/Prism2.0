import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

const PROTECTED_PREFIXES = [
  "/dashboard",
  "/bank",
  "/projects",
  "/settings",
  "/summary",
  "/intuition",
  "/citation-map",
  "/future-work",
  "/papers",
  "/research",
];

function isProtectedPath(pathname: string): boolean {
  return PROTECTED_PREFIXES.some(
    (prefix) => pathname === prefix || pathname.startsWith(`${prefix}/`)
  );
}

/**
 * Next.js 16 Proxy providing an optimistic cookie-based auth gate so unauthenticated
 * requests redirect to /login before downloading workspace bundles.
 */
export function proxy(request: NextRequest) {
  const { pathname, search } = request.nextUrl;
  if (!isProtectedPath(pathname)) {
    return NextResponse.next();
  }

  const hasRefreshCookie = Boolean(request.cookies.get("prism_refresh_token")?.value);
  const hasSessionHint = Boolean(request.cookies.get("prism_has_session")?.value);

  if (!hasRefreshCookie && !hasSessionHint) {
    const loginUrl = new URL("/login", request.url);
    loginUrl.searchParams.set("next", `${pathname}${search}`);
    return NextResponse.redirect(loginUrl);
  }

  return NextResponse.next();
}

export const config = {
  matcher: [
    "/dashboard/:path*",
    "/bank/:path*",
    "/projects/:path*",
    "/settings/:path*",
    "/summary/:path*",
    "/intuition/:path*",
    "/citation-map/:path*",
    "/future-work/:path*",
    "/papers/:path*",
    "/research/:path*",
  ],
};