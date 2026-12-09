using System.Collections.Generic;
using Godot;

/// <summary>Something on the casket the pointer can take hold of and work.</summary>
public interface IGrip
{
    string[] Views { get; }
    bool Pick(Vector3 o, Vector3 d);
    void Grab(Vector3 o, Vector3 d);
    void Drag(Vector3 o, Vector3 d);
    void Release();
    void Apply();
}

/// <summary>
/// How the pointer takes hold of a mechanism: a rotary part is dragged round its own axis, a sliding part
/// along its own line, each in its own plane of motion. Picking is done with geometry, not physics bodies.
/// </summary>
public static class Interact
{
    /// <summary>Gathers meshes under one pivot so they move as a single part. The meshes keep their place in the world.</summary>
    public static Node3D MakePart(Node3D parent, Vector3 pivot, IEnumerable<MeshInstance3D> meshes)
    {
        var p = new Node3D();
        parent.AddChild(p);
        p.GlobalPosition = pivot;
        foreach (var m in meshes)
        {
            if (m == null)
                continue;
            var xf = m.GlobalTransform;
            m.GetParent().RemoveChild(m);
            p.AddChild(m);
            m.GlobalTransform = xf;
        }
        return p;
    }

    /// <summary>The box, in the world, round every mesh under a node.</summary>
    public static Aabb Bounds(Node3D node)
    {
        var list = new List<MeshInstance3D>();
        foreach (var n in node.FindChildren("*", "MeshInstance3D", true, false))
            list.Add((MeshInstance3D)n);
        if (node is MeshInstance3D self)
            list.Add(self);
        var box = new Aabb();
        bool first = true;
        foreach (var m in list)
        {
            var b = m.GlobalTransform * m.GetAabb();
            box = first ? b : box.Merge(b);
            first = false;
        }
        return box;
    }

    /// <summary>A part's box in its own space. Call while the part still stands as it was modelled.</summary>
    public static Aabb LocalBounds(Node3D part, float grow = 0f)
    {
        var b = Bounds(part);
        return new Aabb(b.Position - part.GlobalPosition, b.Size).Grow(grow);
    }

    /// <summary>Where a ray first meets a box, or null.</summary>
    public static Vector3? RayBox(Aabb box, Vector3 o, Vector3 d)
    {
        float t0 = 0f, t1 = float.MaxValue;
        Vector3 lo = box.Position, hi = box.End;
        for (int i = 0; i < 3; i++)
        {
            if (Mathf.Abs(d[i]) < 1e-9f)
            {
                if (o[i] < lo[i] || o[i] > hi[i])
                    return null;
                continue;
            }
            float a = (lo[i] - o[i]) / d[i];
            float b = (hi[i] - o[i]) / d[i];
            if (a > b)
                (a, b) = (b, a);
            t0 = Mathf.Max(t0, a);
            t1 = Mathf.Min(t1, b);
            if (t0 > t1)
                return null;
        }
        return o + d * t0;
    }
}

/// <summary>A part that turns: a dial, a ring, a wheel.</summary>
public class TurnGrip : IGrip
{
    public Node3D Part;
    public Mech Mech;
    public Vector3 Centre;
    public Vector3 Axis;                    // out of the face, toward the viewer
    public Vector3 Up = Vector3.Up;
    public float Inner;                     // the ring of the face that takes hold of this part
    public float Outer = 0.1f;
    public float MinTrack = 0.006f;         // nearer the centre than this, the angle is not trusted
    public double ModelX;                   // the mech value the part was modelled at
    public double Sign = 1.0;               // +1: x grows clockwise as the viewer sees it
    public Node3D Frame;                    // Centre, Axis and Up are in this node's space; the world when null
    public Aabb? Box;                       // when set, the part is picked by this box, which turns with it
    public string[] Views { get; set; } = System.Array.Empty<string>();

    private float _last;

    /// <summary>Where the ray meets the face: clockwise angle from up, and radius.</summary>
    private bool Polar(Vector3 o, Vector3 d, out float angle, out float radius)
    {
        angle = 0f;
        radius = 0f;
        if (Frame != null)
        {
            var inv = Frame.GlobalTransform.AffineInverse();
            o = inv * o;
            d = inv.Basis * d;
        }
        float denom = d.Dot(Axis);
        if (Mathf.Abs(denom) < 1e-4f)
            return false;
        float t = (Centre - o).Dot(Axis) / denom;
        if (t <= 0f)
            return false;
        var p = o + d * t - Centre;
        var right = Up.Cross(Axis);
        angle = Mathf.Atan2(p.Dot(right), p.Dot(Up));
        radius = p.Length();
        return true;
    }

    public bool Pick(Vector3 o, Vector3 d)
    {
        if (Mech.Locked || !Part.IsVisibleInTree())
            return false;
        if (Box is Aabb box)
        {
            var inv = Part.GlobalTransform.AffineInverse();
            return Interact.RayBox(box, inv * o, inv.Basis * d) != null;
        }
        return Polar(o, d, out _, out float r) && r >= Inner && r < Outer;
    }

    public void Grab(Vector3 o, Vector3 d)
    {
        Mech.Grab();
        Polar(o, d, out _last, out _);
    }

    public void Drag(Vector3 o, Vector3 d)
    {
        if (!Polar(o, d, out float a, out float r))
            return;
        if (r > MinTrack)
            Mech.Target += Sign * Mathf.Wrap(a - _last, -Mathf.Pi, Mathf.Pi);
        _last = a;
    }

    public void Release() => Mech.Release();

    public void Apply() => Part.Basis = new Basis(Axis, (float)(-Sign * (Mech.X - ModelX)));
}

/// <summary>A part that slides: a drawer, a bolt.</summary>
public class SlideGrip : IGrip
{
    public Node3D Part;
    public Mech Mech;
    public Vector3 Axis;                    // the way the part travels as x grows
    public Vector3 PlaneN = Vector3.Up;     // the drag is read on a plane with this normal, through the grab point
    public Aabb Box;                        // the part's box at x = 0
    public string[] Views { get; set; } = System.Array.Empty<string>();

    private Vector3 _base;
    private Vector3 _grab;
    private float _last;

    public void Setup(Aabb atRest)
    {
        _base = Part.GlobalPosition;
        Box = atRest;
    }

    private Vector3? Hit(Vector3 o, Vector3 d) =>
        Interact.RayBox(new Aabb(Box.Position + Axis * (float)Mech.X, Box.Size), o, d);

    public bool Pick(Vector3 o, Vector3 d) => !Mech.Locked && Hit(o, d) != null;

    private float? Coord(Vector3 o, Vector3 d)
    {
        float denom = d.Dot(PlaneN);
        if (Mathf.Abs(denom) < 1e-4f)
            return null;
        float t = (_grab - o).Dot(PlaneN) / denom;
        if (t <= 0f)
            return null;
        return (o + d * t).Dot(Axis);
    }

    public void Grab(Vector3 o, Vector3 d)
    {
        Mech.Grab();
        _grab = Hit(o, d) ?? Part.GlobalPosition;
        _last = Coord(o, d) ?? 0f;
    }

    public void Drag(Vector3 o, Vector3 d)
    {
        if (Coord(o, d) is not float c)
            return;
        Mech.Target += c - _last;
        _last = c;
    }

    public void Release() => Mech.Release();

    public void Apply() => Part.GlobalPosition = _base + Axis * (float)Mech.X;
}
