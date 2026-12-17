FeatureScript 3149;
import(path : "onshape/std/common.fs", version : "3149.0");

// Firefly v0.4 shooter side plate (team 25756 Nano Ninjas).
// Layout constants (mm, plate frame: X along the robot, Y = height above the rotating plate, Z = outward from the inner face)
// are generated from the build123d pipeline (firefly4.py, side_plate_nodes / side_plate_outline) so both CAD paths agree.
const HULL = [[-104, 44.0, 6], [56, 44.0, 6], [-73.484, 79.746, 14], [97.254, 55.991, 19], [-99.984, 42.046, 8], [-35.984, 118.046, 8], [-30.887, 99.609, 6], [-119.77, 87.907, 6], [36.046, 55.843, 7], [77.675, 40.691, 7], [49.727, 93.431, 7], [91.355, 78.279, 7]];
const NODES = [[-73.484, 79.746, 17.0], [-100, 43.0, 6.0], [54, 43.0, 6.0], [-99.984, 42.046, 9.0], [-35.984, 118.046, 9.0], [-30.887, 99.609, 7.5], [-119.77, 87.907, 7.5], [36.986, 55.501, 8.0], [76.735, 41.033, 8.0], [6.916, 66.446, 6.5], [50.667, 93.089, 8.0], [90.416, 78.621, 8.0], [20.597, 104.033, 6.5], [91.311, 56.818, 20.0], [100.225, 55.577, 20.0], [-18.68, 98.371, 8.0], [49.615, 88.869, 8.0], [-36.0, 44.0, 8.0], [36.0, 44.0, 8.0]];
const EDGES = [[0, 1], [0, 4], [0, 5], [0, 6], [0, 17], [1, 3], [1, 6], [1, 17], [2, 7], [2, 8], [2, 11], [2, 13], [2, 16], [2, 18], [3, 6], [3, 17], [4, 5], [4, 6], [4, 12], [4, 15], [5, 15], [5, 17], [7, 9], [7, 16], [7, 18], [8, 13], [8, 14], [8, 17], [8, 18], [9, 12], [9, 15], [9, 16], [9, 17], [9, 18], [10, 11], [10, 12], [10, 16], [11, 13], [11, 14], [11, 16], [12, 15], [12, 16], [13, 14], [15, 17], [17, 18]];
const ZMIN = 38.0;
const WC = [-73.484, 79.746];
const MOTOR = [97.254, 55.991];
const BELT_DIR = [0.9904593317006678, -0.137805341866948];
const HOLES = [[-99.984, 42.046], [-35.984, 118.046], [-30.887, 99.609], [-119.77, 87.907]];
const SLOTS = [[[36.986, 55.501], [76.735, 41.033]], [[50.667, 93.089], [90.416, 78.621]]];
const ANCHORS = [[6.916, 66.446], [20.597, 104.033]];
const LEGS = [[-18.68, 98.371], [49.615, 88.869]];
const FEET_X = [-36.0, 36.0];
const FOOT_Z = 15.0;            // foot screw distance outward from the inner face (y 68 - Y0 53)
const GUSSETS = [[-86, 13], [-60, 13], [-30, 6], [0, 6]];   // [x, height]: kept below the belt path

function mmv(x, y) { return vector(x, y) * millimeter; }

function hull2d(pts is array) returns array
{
    var p = sort(pts, function(a, b) { return (a[0] == b[0]) ? (a[1] - b[1]) : (a[0] - b[0]); });
    var lower = [];
    for (var q in p)
    {
        while (size(lower) >= 2 && (lower[size(lower) - 1][0] - lower[size(lower) - 2][0]) * (q[1] - lower[size(lower) - 2][1]) - (lower[size(lower) - 1][1] - lower[size(lower) - 2][1]) * (q[0] - lower[size(lower) - 2][0]) <= 0)
            lower = resize(lower, size(lower) - 1);
        lower = append(lower, q);
    }
    var upper = [];
    for (var i = size(p) - 1; i >= 0; i -= 1)
    {
        const q = p[i];
        while (size(upper) >= 2 && (upper[size(upper) - 1][0] - upper[size(upper) - 2][0]) * (q[1] - upper[size(upper) - 2][1]) - (upper[size(upper) - 1][1] - upper[size(upper) - 2][1]) * (q[0] - upper[size(upper) - 2][0]) <= 0)
            upper = resize(upper, size(upper) - 1);
        upper = append(upper, q);
    }
    return concatenateArrays([resize(lower, size(lower) - 1), resize(upper, size(upper) - 1)]);
}

// convex hull of discs shrunk by "inset", clipped at y >= ymin  (offset of a disc hull = hull of offset discs)
function discHull(circles is array, inset is number, ymin is number) returns array
{
    var pts = [];
    for (var c in circles)
    {
        const r = max(c[2] - inset, 0.05);
        for (var k = 0; k < 48; k += 1)
        {
            const a = k * 7.5 * degree;
            pts = append(pts, [c[0] + r * cos(a), max(c[1] + r * sin(a), ymin)]);
        }
    }
    return hull2d(pts);
}

function prismTool(context is Context, id is Id, pts is array, z0 is number, z1 is number) returns Query
{
    const sk = newSketchOnPlane(context, id + "sk", { "sketchPlane" : plane(vector(0, 0, z0) * millimeter, vector(0, 0, 1)) });
    var v = [];
    for (var q in pts) v = append(v, mmv(q[0], q[1]));
    v = append(v, v[0]);
    skPolyline(sk, "poly", { "points" : v });
    skSolve(sk);
    opExtrude(context, id + "ex", { "entities" : qSketchRegion(id + "sk"), "direction" : vector(0, 0, 1),
                "endBound" : BoundingType.BLIND, "endDepth" : (z1 - z0) * millimeter });
    opDeleteBodies(context, id + "del", { "entities" : qCreatedBy(id + "sk", EntityType.BODY) });
    return qCreatedBy(id + "ex", EntityType.BODY);
}

function cylTool(context is Context, id is Id, c is array, d is number, z0 is number, z1 is number) returns Query
{
    fCylinder(context, id, { "bottomCenter" : vector(c[0], c[1], z0) * millimeter, "topCenter" : vector(c[0], c[1], z1) * millimeter, "radius" : d / 2 * millimeter });
    return qCreatedBy(id, EntityType.BODY);
}

// stadium (slot) between two centres, width w
function slotPts(a is array, b is array, w is number) returns array
{
    var pts = [];
    for (var e in [a, b])
        for (var k = 0; k < 24; k += 1)
        {
            const t = k * 15 * degree;
            pts = append(pts, [e[0] + w / 2 * cos(t), e[1] + w / 2 * sin(t)]);
        }
    return hull2d(pts);
}

function ribPts(a is array, b is array, w is number) returns array
{
    const L = sqrt((b[0] - a[0]) ^ 2 + (b[1] - a[1]) ^ 2);
    const nx = -(b[1] - a[1]) / L * w / 2;
    const ny = (b[0] - a[0]) / L * w / 2;
    return [[a[0] + nx, a[1] + ny], [b[0] + nx, b[1] + ny], [b[0] - nx, b[1] - ny], [a[0] - nx, a[1] - ny]];
}

function cut(context is Context, id is Id, target is Query, tools is Query)
{
    opBoolean(context, id, { "tools" : tools, "targets" : target, "operationType" : BooleanOperationType.SUBTRACTION });
}

annotation { "Feature Type Name" : "FireflySidePlate",
              "Feature Type Description" : "Firefly v0.4 shooter side plate: hull outline from the load points, triangulated lightening pockets, flanged-bearing pocket, slotted motor mount, ramp-pin slots, foot flange with gussets." }
export const fireflySidePlate = defineFeature(function(context is Context, id is Id, definition is map)
    precondition
    {
        annotation { "Name" : "Motor side (else plain side)" }
        definition.motorSide is boolean;
        annotation { "Name" : "Plate thickness" }
        isLength(definition.thickness, { (millimeter) : [4, 8, 20] } as LengthBoundSpec);
        annotation { "Name" : "Lighten (triangulated pockets)" }
        definition.lighten is boolean;
        annotation { "Name" : "Rim width" }
        isLength(definition.rim, { (millimeter) : [2, 8, 20] } as LengthBoundSpec);
        annotation { "Name" : "Rib width" }
        isLength(definition.rib, { (millimeter) : [2, 9, 20] } as LengthBoundSpec);
        annotation { "Name" : "Solid root band above the foot flange (FEA)" }
        isLength(definition.rootBand, { (millimeter) : [0, 34, 80] } as LengthBoundSpec);
        annotation { "Name" : "Pocket corner radius" }
        isLength(definition.pocketRadius, { (millimeter) : [0.5, 3, 10] } as LengthBoundSpec);
        annotation { "Name" : "Bearing pocket diameter (1611 OD 14 + print clearance)" }
        isLength(definition.bearingBore, { (millimeter) : [13, 14.1, 16] } as LengthBoundSpec);
        annotation { "Name" : "Bearing retaining lip" }
        isLength(definition.lip, { (millimeter) : [0.8, 1.5, 4] } as LengthBoundSpec);
        annotation { "Name" : "Motor slot toward wheel (belt fitting)" }
        isLength(definition.slotIn, { (millimeter) : [0, 6, 15] } as LengthBoundSpec);
        annotation { "Name" : "Motor slot away from wheel (tension)" }
        isLength(definition.slotOut, { (millimeter) : [0, 3, 15] } as LengthBoundSpec);
        annotation { "Name" : "M4 clearance" }
        isLength(definition.m4, { (millimeter) : [4, 4.5, 5] } as LengthBoundSpec);
        annotation { "Name" : "Heat-set insert hole" }
        isLength(definition.insert, { (millimeter) : [4.5, 5.6, 7] } as LengthBoundSpec);
    }
    {
        const T = definition.thickness / millimeter;
        const rim = definition.rim / millimeter;
        const m4 = definition.m4 / millimeter;
        const ins = definition.insert / millimeter;
        // 1 outline plate
        var plate = prismTool(context, id + "plate", discHull(HULL, 0, ZMIN), 0, T);
        // 2 foot flange (outward, along X) and three gussets clear of the foot screws
        const flange = prismTool(context, id + "flange", [[-104, ZMIN], [52, ZMIN], [52, ZMIN + 6], [-104, ZMIN + 6]], 0, T + 15);
        opBoolean(context, id + "u1", { "tools" : qUnion([plate, flange]), "operationType" : BooleanOperationType.UNION });
        // the plate is tracked by a point inside the foot flange (never inside any tool body)
        plate = qContainsPoint(qCreatedBy(id, EntityType.BODY), vector(-50, ZMIN + 3, T + 10) * millimeter);
        for (var g in GUSSETS)
        {
            const gx = g[0];
            const gid = id + ("g" ~ (gx + 100));
            const sk = newSketchOnPlane(context, gid + "sk", { "sketchPlane" : plane(vector(gx - 2, 0, 0) * millimeter, vector(1, 0, 0), vector(0, 1, 0)) });
            skPolyline(sk, "tri", { "points" : [mmv(ZMIN + 6, T), mmv(ZMIN + 6, T + 13), mmv(ZMIN + 6 + g[1], T), mmv(ZMIN + 6, T)] });
            skSolve(sk);
            opExtrude(context, gid + "ex", { "entities" : qSketchRegion(gid + "sk"), "direction" : vector(1, 0, 0), "endBound" : BoundingType.BLIND, "endDepth" : 4 * millimeter });
            opDeleteBodies(context, gid + "del", { "entities" : qCreatedBy(gid + "sk", EntityType.BODY) });
            opBoolean(context, gid + "u", { "tools" : qUnion([plate, qCreatedBy(gid + "ex", EntityType.BODY)]), "operationType" : BooleanOperationType.UNION });
        }
        // 3 triangulated lightening: pocket = (outline inset by rim) - (node bosses + Delaunay ribs), corners rounded
        if (definition.lighten)
        {
            const inner = prismTool(context, id + "inner", discHull(HULL, rim, ZMIN + rim + 6), -1, T + 1);
            var keep = [];
            for (var i = 0; i < size(NODES); i += 1)
                keep = append(keep, cylTool(context, id + ("n" ~ i), NODES[i], 2 * NODES[i][2], -2, T + 2));
            for (var i = 0; i < size(EDGES); i += 1)
                keep = append(keep, prismTool(context, id + ("r" ~ i), ribPts(NODES[EDGES[i][0]], NODES[EDGES[i][1]], definition.rib / millimeter), -2, T + 2));
            if (definition.rootBand > 0.5 * millimeter)
                keep = append(keep, prismTool(context, id + "band", [[-104, ZMIN - 1], [56, ZMIN - 1], [56, ZMIN + definition.rootBand / millimeter], [-104, ZMIN + definition.rootBand / millimeter]], -2, T + 2));
            cut(context, id + "pk", inner, qUnion(keep));
            const pr = definition.pocketRadius;
            const pockets = evaluateQuery(context, inner);
            var deleted = 0;
            for (var i = 0; i < size(pockets); i += 1)
            {
                if (evVolume(context, { "entities" : pockets[i] }) < 70 * (T + 2) * millimeter ^ 3)
                {
                    opDeleteBodies(context, id + ("small" ~ i), { "entities" : pockets[i] });
                    deleted += 1;
                }
            }
            var filleted = "yes";
            try silent
            {
                opFillet(context, id + "pr", { "entities" : qParallelEdges(qOwnedByBody(inner, EntityType.EDGE), vector(0, 0, 1)), "radius" : pr });
            }
            catch { filleted = "no"; }
            println("FIREFLY_POCKETS total=" ~ size(pockets) ~ " small_removed=" ~ deleted ~ " corner_fillet=" ~ filleted);
            cut(context, id + "lighten", plate, inner);
        }
        // 4 bearing: shaft clearance through, pocket from the outer face leaving a lip, flange seat
        cut(context, id + "bore", plate, cylTool(context, id + "boreT", WC, 10, -1, T + 1));
        cut(context, id + "brg", plate, cylTool(context, id + "brgT", WC, definition.bearingBore / millimeter, definition.lip / millimeter, T + 1));
        cut(context, id + "fl", plate, cylTool(context, id + "flT", WC, 15.4, T - 1.1, T + 1));
        // 5 brace and guard screws, spring anchors
        var holes = [];
        for (var i = 0; i < size(HOLES); i += 1) holes = append(holes, cylTool(context, id + ("h" ~ i), HOLES[i], m4, -1, T + 1));
        for (var i = 0; i < size(ANCHORS); i += 1) holes = append(holes, cylTool(context, id + ("a" ~ i), ANCHORS[i], m4, -1, T + 1));
        // 6 floating-ramp pin slots
        for (var i = 0; i < size(SLOTS); i += 1) holes = append(holes, prismTool(context, id + ("s" ~ i), slotPts(SLOTS[i][0], SLOTS[i][1], 6.3), -1, T + 1));
        // 7 motor: slotted 16 mm pattern along the belt line (motor side), or clearance (plain side)
        if (definition.motorSide)
        {
            const si = definition.slotIn / millimeter;
            const so = definition.slotOut / millimeter;
            const a = [MOTOR[0] - BELT_DIR[0] * si, MOTOR[1] - BELT_DIR[1] * si];
            const b = [MOTOR[0] + BELT_DIR[0] * so, MOTOR[1] + BELT_DIR[1] * so];
            holes = append(holes, prismTool(context, id + "mslot", slotPts(a, b, 14.5), -1, T + 1));
            for (var dx in [-8, 8]) for (var dz in [-8, 8])
            {
                const k = "m" ~ (dx + 10) ~ "_" ~ (dz + 10);
                holes = append(holes, prismTool(context, id + (k ~ "c"), slotPts([a[0] + dx, a[1] + dz], [b[0] + dx, b[1] + dz], m4), -1, T + 1));
                holes = append(holes, prismTool(context, id + (k ~ "h"), slotPts([a[0] + dx, a[1] + dz], [b[0] + dx, b[1] + dz], 8), T - 4, T + 1));
            }
            for (var i = 0; i < size(LEGS); i += 1) holes = append(holes, cylTool(context, id + ("leg" ~ i), LEGS[i], ins, T - 7, T + 1));
        }
        else
            holes = append(holes, cylTool(context, id + "mclr", MOTOR, 40, -1, T + 1));
        cut(context, id + "holes", plate, qUnion(holes));
        // 8 foot screws: vertical (plate Y) through the flange, counterbore above it
        for (var x in FEET_X)
        {
            fCylinder(context, id + ("ft" ~ (x + 100)), { "bottomCenter" : vector(x, ZMIN - 1, FOOT_Z) * millimeter, "topCenter" : vector(x, ZMIN + 7, FOOT_Z) * millimeter, "radius" : m4 / 2 * millimeter });
            fCylinder(context, id + ("fc" ~ (x + 100)), { "bottomCenter" : vector(x, ZMIN + 6, FOOT_Z) * millimeter, "topCenter" : vector(x, ZMIN + 20, FOOT_Z) * millimeter, "radius" : 4.5 * millimeter });
            cut(context, id + ("fcut" ~ (x + 100)), plate, qUnion([qCreatedBy(id + ("ft" ~ (x + 100)), EntityType.BODY), qCreatedBy(id + ("fc" ~ (x + 100)), EntityType.BODY)]));
        }
        println("FIREFLY_CHECK bodies=" ~ size(evaluateQuery(context, qCreatedBy(id, EntityType.BODY))) ~ " volume_mm3=" ~ roundToPrecision(evVolume(context, { "entities" : plate }) / millimeter ^ 3, 0)
                ~ " faces=" ~ size(evaluateQuery(context, qOwnedByBody(plate, EntityType.FACE))));
        setProperty(context, { "entities" : plate, "propertyType" : PropertyType.NAME, "value" : definition.motorSide ? "side_plate_motor" : "side_plate_plain" });
    }, { motorSide : true, thickness : 8 * millimeter, lighten : true, rim : 8 * millimeter, rib : 9 * millimeter, rootBand : 34 * millimeter, pocketRadius : 3 * millimeter,
          bearingBore : 14.1 * millimeter, lip : 1.5 * millimeter, slotIn : 6 * millimeter, slotOut : 3 * millimeter, m4 : 4.5 * millimeter, insert : 5.6 * millimeter });
