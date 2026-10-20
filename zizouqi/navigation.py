"""Flat autochess board occupation and deterministic routing around units."""
from heapq import heappop, heappush
from math import floor, hypot


def cell(x, y):
    return floor(x), floor(y)


def blocks(unit, other):
    return other is not unit and other.alive and ('vehicle' in (unit.kind, other.kind))


def can_move(unit, x, y, units):
    if not (0 <= x < 24 and 0 <= y < 16):
        return False
    dx, dy = x-unit.x, y-unit.y
    length2 = dx*dx+dy*dy
    for other in units:
        if not blocks(unit, other):
            continue
        if cell(x, y) == cell(other.x, other.y):
            return False
        t = max(0., min(1., ((other.x-unit.x)*dx+(other.y-unit.y)*dy)/length2)) if length2 else 0.
        if hypot(other.x-unit.x-t*dx, other.y-unit.y-t*dy) < .8-1e-9:
            return False
    return True


def next_position(unit, target, distance, attack_range, units):
    """Try the direct step, then find a free grid route to firing range."""
    dx, dy = target.x-unit.x, target.y-unit.y
    length = hypot(dx, dy)
    if not length or not distance:
        return unit.x, unit.y
    waypoint = unit._waypoint
    if waypoint is not None:
        wx, wy = waypoint[0]-unit.x, waypoint[1]-unit.y
        waypoint_distance = hypot(wx, wy)
        if waypoint_distance > 1e-7:
            step = min(distance, waypoint_distance)
            candidate = unit.x+wx/waypoint_distance*step, unit.y+wy/waypoint_distance*step
            if can_move(unit, *candidate, units):
                if step >= waypoint_distance:
                    unit._waypoint = None
                return candidate
        unit._waypoint = None
    direct = unit.x+dx/length*distance, unit.y+dy/length*distance
    if can_move(unit, *direct, units):
        return direct
    occupied = {cell(other.x, other.y) for other in units if blocks(unit, other)}
    start = cell(unit.x, unit.y)
    queue = [(0., 0., start)]
    previous, costs = {}, {start: 0.}
    destination = None
    while queue:
        _, cost, current = heappop(queue)
        if cost > costs[current]+1e-9:
            continue
        cx, cy = current
        if current != start and hypot(cx+.5-target.x, cy+.5-target.y) <= max(.9, attack_range):
            destination = current
            break
        for ox, oy in ((-1, 0), (0, -1), (0, 1), (1, 0), (-1, -1), (-1, 1), (1, -1), (1, 1)):
            neighbor = cx+ox, cy+oy
            if not (0 <= neighbor[0] < 24 and 0 <= neighbor[1] < 16) or neighbor in occupied:
                continue
            if ox and oy and ((cx+ox, cy) in occupied or (cx, cy+oy) in occupied):
                continue
            new_cost = cost+hypot(ox, oy)
            if new_cost >= costs.get(neighbor, float('inf')):
                continue
            costs[neighbor], previous[neighbor] = new_cost, current
            heuristic = max(0., hypot(neighbor[0]+.5-target.x, neighbor[1]+.5-target.y)-attack_range)
            heappush(queue, (new_cost+heuristic, new_cost, neighbor))
    if destination is None:
        return unit.x, unit.y
    while previous[destination] != start:
        destination = previous[destination]
    wx, wy = destination[0]+.5-unit.x, destination[1]+.5-unit.y
    unit._waypoint = destination[0]+.5, destination[1]+.5
    length = hypot(wx, wy)
    step = min(distance, length)
    candidate = unit.x+wx/length*step, unit.y+wy/length*step
    return candidate if can_move(unit, *candidate, units) else (unit.x, unit.y)
