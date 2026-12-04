
export interface RouteRequest {
    origin: string;
    destination: string;
}

export interface GeocodedLocation {
    latitude: number;
    longitude: number;
    display_name: string;
}

export interface RouteGeometry {
    type: "LineString";
    coordinates: [number, number][];
}

export interface RouteOption {
    route_id: number;
    distance_meters: number;
    duration_seconds: number;
    geometry: RouteGeometry;
    legs: unknown[];
}

export interface RouteResponse {
    origin: GeocodedLocation;
    destination: GeocodedLocation;
    route_count: number;
    routes: RouteOption[];
}
