
export interface TripAnalysisRequest {
    origin: string;
    destination: string;

    origin_coordinates?: {
        latitude: number;
        longitude: number;
    };

    destination_coordinates?: {
        latitude: number;
        longitude: number;
    };

    departure_time: string;
    load_weight: number;
    interval_miles: 10 | 25 | 50;
}

export interface GeocodedLocation {
    latitude: number;
    longitude: number;
    display_name: string;
}

export type RiskLevel =
    | "low"
    | "moderate"
    | "high"
    | "severe"
    | "no_travel"
    | "unknown";

export interface WeatherData {
    status: "available" | "unknown";
    precipitation_hour_end?: string;
    reason?: string;
    wind_mph: number | null;
    rain_in_hr: number | null;
    snow_in_hr: number | null;
}

export interface CheckpointRisk {
    level: RiskLevel;
    score: number | null;
    base_wind_level: RiskLevel;
    wind_level: RiskLevel;
    rain_level: RiskLevel;
    snow_level: RiskLevel;
    load_rule: string | null;
    weather_complete: boolean;
}

export interface HourlyWeatherData {
    time: string[];
    wind_speed_10m: (number | null)[];
    rain: (number | null)[];
    showers: (number | null)[];
    snowfall: (number | null)[];
}

export interface Checkpoint {
    checkpoint_id: number;
    latitude: number;
    longitude: number;
    distance_meters: number;
    distance_miles: number;
    elapsed_seconds: number;
    eta: string;
    eta_method: string;
    weather: WeatherData;
    risk: CheckpointRisk;
    hourly?: HourlyWeatherData;
    hourly_units?: Record<string, string>;
}

export interface RouteGeometry {
    type: "LineString";
    coordinates: [number, number][];
}

export interface RouteSummary {
    distance_miles: number;
    duration_seconds: number;
    low_miles: number;
    moderate_miles: number;
    high_miles: number;
    severe_miles: number;
    no_travel_miles: number;
    unknown_miles: number;
    average_risk: number | null;
    has_no_travel: boolean;
    has_unknown_weather: boolean;
    eligible: boolean;
}

export interface AnalyzedRoute {
    route_id: number;
    distance_meters: number;
    duration_seconds: number;
    geometry: RouteGeometry;
    checkpoints: Checkpoint[];
    checkpoint_count: number;
    arrival_time: string;
    summary: RouteSummary;
}

export interface RouteRecommendation {
    recommended_route_id: number | null;
    ranked_route_ids: number[];
}

export interface TripAnalysisResponse {
    origin: GeocodedLocation;
    destination: GeocodedLocation;
    departure_time: string;
    load_weight: number;
    interval_miles: number;
    route_count: number;
    routes: AnalyzedRoute[];
    recommendation: RouteRecommendation;
    warnings: string[];
}
