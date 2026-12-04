import { apiClient } from "./client";

import type {
    RouteRequest,
    RouteResponse,
} from "../types/route";

export async function generateRoutes(
    request: RouteRequest
): Promise<RouteResponse> {
    const response = await apiClient.post<RouteResponse>(
        "/routes/",
        request,
        { timeout: 75000 }
    );

    return response.data;
}