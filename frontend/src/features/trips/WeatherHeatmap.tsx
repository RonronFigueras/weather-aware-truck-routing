
import { useMemo } from "react";
import { Polyline } from "react-leaflet";
import type { LatLngTuple } from "leaflet";

import type {
    AnalyzedRoute,
    RiskLevel,
} from "../../types/trip";

interface WeatherHeatmapProps {
    routes: AnalyzedRoute[];
    departureTime: string;
    forecastHour: number;
    loadWeight: number;
}

type Coordinate = [number, number];

interface WeatherValues {
    wind: number | null;
    rain: number | null;
    snow: number | null;
}

interface WeatherSegment {
    key: string;
    positions: LatLngTuple[];
    risk: RiskLevel;
}

const EARTH_RADIUS_METERS = 6371000;

const RISK_COLORS: Record<RiskLevel, string> = {
    low: "#16a34a",
    moderate: "#ca8a04",
    high: "#ea580c",
    severe: "#dc2626",
    no_travel: "#7f1d1d",
    unknown: "#64748b",
};

const RISK_SCORES: Record<Exclude<RiskLevel, "unknown">, number> = {
    low: 0,
    moderate: 1,
    high: 2,
    severe: 3,
    no_travel: 4,
};

function readValue(
    values: (number | null)[],
    index: number
): number | null {
    const value = values[index];

    return typeof value === "number" &&
        Number.isFinite(value) &&
        value >= 0
        ? value
        : null;
}

function parseForecastTime(value: string): number {
    const hasTimezone = /Z$|[+-]\d{2}:\d{2}$/.test(value);

    return new Date(
        hasTimezone ? value : `${value}Z`
    ).getTime();
}

function getWeatherAtHour(
    checkpoint: AnalyzedRoute["checkpoints"][number],
    departureTime: string,
    forecastHour: number
): WeatherValues | null {

    const hourly = checkpoint.hourly;

    if (!hourly || hourly.time.length === 0) {
        return null;
    }

    const targetTime =
        new Date(departureTime).getTime() +
        forecastHour * 60 * 60 * 1000;

    const times = hourly.time.map(parseForecastTime);

    if (
        !Number.isFinite(targetTime) ||
        targetTime < times[0] ||
        targetTime > times[times.length - 1]
    ) {
        return null;
    }

    const index = times.findIndex(
        (time) => time >= targetTime
    );

    if (index === -1) {
        return null;
    }

    // Interpolate wind speed at the selected timestamp.
    let wind = readValue(hourly.wind_speed_10m, index);

    if (targetTime < times[index] && index > 0) {
        const previousWind = readValue(
            hourly.wind_speed_10m,
            index - 1
        );

        const currentWind = wind;

        if (previousWind !== null && currentWind !== null) {
            const ratio =
                (targetTime - times[index - 1]) /
                (times[index] - times[index - 1]);

            wind = previousWind +
                ratio * (currentWind - previousWind);
        } else {
            wind = null;
        }
    }

    // Rain and snowfall are preceding-hour accumulations.
    const rain = readValue(hourly.rain, index);
    const showers = readValue(hourly.showers, index);
    const snow = readValue(hourly.snowfall, index);

    return {
        wind,
        rain:
            rain !== null && showers !== null
                ? rain + showers
                : null,
        snow,
    };
}

function classifyCheckpointWeather(
    weather: WeatherValues | null,
    loadWeight: number
): RiskLevel {

    if (!weather) {
        return "unknown";
    }

    const { wind, rain, snow } = weather;

    let windRisk: RiskLevel;

    if (wind === null) {
        windRisk = "unknown";
    } else if (wind >= 55) {
        windRisk = "no_travel";
    } else if (wind >= 45) {
        windRisk = "severe";
    } else if (wind >= 35) {
        windRisk = "high";
    } else if (wind >= 25) {
        windRisk = "moderate";
    } else {
        windRisk = "low";
    }

    // Apply assessment cargo-weight rules.
    if (windRisk === "severe" && loadWeight > 30000) {
        windRisk = "no_travel";
    } else if (windRisk === "high" && loadWeight > 40000) {
        windRisk = "severe";
    }

    let rainRisk: RiskLevel;

    if (rain === null) {
        rainRisk = "unknown";
    } else if (rain > 1.0) {
        rainRisk = "no_travel";
    } else if (rain >= 0.50) {
        rainRisk = "severe";
    } else if (rain >= 0.25) {
        rainRisk = "high";
    } else if (rain >= 0.10) {
        rainRisk = "moderate";
    } else {
        rainRisk = "low";
    }

    let snowRisk: RiskLevel;

    if (snow === null) {
        snowRisk = "unknown";
    } else if (snow > 3.0) {
        snowRisk = "no_travel";
    } else if (snow >= 2.0) {
        snowRisk = "severe";
    } else if (snow >= 1.0) {
        snowRisk = "high";
    } else if (snow >= 0.5) {
        snowRisk = "moderate";
    } else {
        snowRisk = "low";
    }

    const risks = [windRisk, rainRisk, snowRisk];

    if (risks.includes("no_travel")) {
        return "no_travel";
    }

    if (risks.includes("unknown")) {
        return "unknown";
    }

    return risks.reduce((worst, current) =>
        RISK_SCORES[current as Exclude<RiskLevel, "unknown">] >
            RISK_SCORES[worst as Exclude<RiskLevel, "unknown">]
            ? current
            : worst
    );
}

function haversineMeters(
    pointA: Coordinate,
    pointB: Coordinate
): number {

    const toRadians = (value: number) =>
        value * Math.PI / 180;

    const [lon1, lat1] = pointA;
    const [lon2, lat2] = pointB;

    const deltaLat = toRadians(lat2 - lat1);
    const deltaLon = toRadians(lon2 - lon1);

    const lat1Rad = toRadians(lat1);
    const lat2Rad = toRadians(lat2);

    const a =
        Math.sin(deltaLat / 2) ** 2 +
        Math.cos(lat1Rad) *
        Math.cos(lat2Rad) *
        Math.sin(deltaLon / 2) ** 2;

    return 2 * EARTH_RADIUS_METERS *
        Math.asin(Math.sqrt(Math.min(1, a)));
}

function getCoordinateAtDistance(
    coordinates: Coordinate[],
    cumulative: number[],
    target: number
): LatLngTuple {

    if (target <= 0) {
        return [
            coordinates[0][1],
            coordinates[0][0],
        ];
    }

    const last = coordinates.length - 1;

    if (target >= cumulative[last]) {
        return [
            coordinates[last][1],
            coordinates[last][0],
        ];
    }

    const index = cumulative.findIndex(
        (distance, i) => i > 0 && distance >= target
    );

    if (index < 1) {
        return [
            coordinates[last][1],
            coordinates[last][0],
        ];
    }

    const start = coordinates[index - 1];
    const end = coordinates[index];

    const segmentLength =
        cumulative[index] - cumulative[index - 1];

    const ratio = segmentLength > 0
        ? (target - cumulative[index - 1]) / segmentLength
        : 0;

    const longitude =
        start[0] + ratio * (end[0] - start[0]);

    const latitude =
        start[1] + ratio * (end[1] - start[1]);

    return [latitude, longitude];
}

function buildSegmentPositions(
    route: AnalyzedRoute,
    cumulative: number[],
    geometryDistance: number,
    startMeters: number,
    endMeters: number
): LatLngTuple[] {

    const coordinates = route.geometry.coordinates;

    const startTarget =
        (startMeters / route.distance_meters) *
        geometryDistance;

    const endTarget =
        (endMeters / route.distance_meters) *
        geometryDistance;

    const positions: LatLngTuple[] = [
        getCoordinateAtDistance(
            coordinates,
            cumulative,
            startTarget
        ),
    ];

    // Preserve all actual road geometry points between checkpoints.
    for (let i = 1; i < coordinates.length - 1; i++) {
        if (
            cumulative[i] > startTarget &&
            cumulative[i] < endTarget
        ) {
            positions.push([
                coordinates[i][1],
                coordinates[i][0],
            ]);
        }
    }

    positions.push(
        getCoordinateAtDistance(
            coordinates,
            cumulative,
            endTarget
        )
    );

    return positions;
}

function combineSegmentRisk(
    first: RiskLevel,
    second: RiskLevel
): RiskLevel {

    if (
        first === "no_travel" ||
        second === "no_travel"
    ) {
        return "no_travel";
    }

    if (first === "unknown" || second === "unknown") {
        return "unknown";
    }

    return RISK_SCORES[first] >= RISK_SCORES[second]
        ? first
        : second;
}

export default function WeatherHeatmap({
    routes,
    departureTime,
    forecastHour,
    loadWeight,
}: WeatherHeatmapProps) {

    const segments = useMemo<WeatherSegment[]>(() => {

        return routes.flatMap((route) => {

            const coordinates = route.geometry.coordinates;

            if (
                coordinates.length < 2 ||
                route.distance_meters <= 0 ||
                route.checkpoints.length < 2
            ) {
                return [];
            }

            // Calculate cumulative distance along actual road geometry.
            const cumulative = [0];

            for (let i = 1; i < coordinates.length; i++) {
                cumulative.push(
                    cumulative[i - 1] +
                    haversineMeters(
                        coordinates[i - 1],
                        coordinates[i]
                    )
                );
            }

            const geometryDistance =
                cumulative[cumulative.length - 1];

            if (geometryDistance <= 0) {
                return [];
            }

            // Recalculate weather risk at the selected forecast hour.
            const checkpointRisks = route.checkpoints.map(
                (checkpoint) => {
                    const weather = getWeatherAtHour(
                        checkpoint,
                        departureTime,
                        forecastHour
                    );

                    return classifyCheckpointWeather(
                        weather,
                        loadWeight
                    );
                }
            );

            const routeSegments: WeatherSegment[] = [];

            for (
                let i = 0;
                i < route.checkpoints.length - 1;
                i++
            ) {

                const start = route.checkpoints[i];
                const end = route.checkpoints[i + 1];

                const risk = combineSegmentRisk(
                    checkpointRisks[i],
                    checkpointRisks[i + 1]
                );

                routeSegments.push({
                    key: `${route.route_id}-${start.checkpoint_id}`,
                    positions: buildSegmentPositions(
                        route,
                        cumulative,
                        geometryDistance,
                        start.distance_meters,
                        end.distance_meters
                    ),
                    risk,
                });
            }

            return routeSegments;
        });

    }, [routes, departureTime, forecastHour, loadWeight]);

    return (
        <>
            {segments.map((segment) => (
                <Polyline
                    key={segment.key}
                    positions={segment.positions}
                    pathOptions={{
                        color: RISK_COLORS[segment.risk],
                        weight: 18,
                        opacity: 0.28,
                        lineCap: "round",
                        lineJoin: "round",
                    }}
                />
            ))}
        </>
    );
}
