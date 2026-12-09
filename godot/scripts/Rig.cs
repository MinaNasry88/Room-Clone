using System.Collections.Generic;
using Godot;

/// <summary>
/// The camera: a set of named views it leans between, and a walk round the casket from the whole-casket
/// view. Lens lengths are 35 mm-equivalent, as in the Blender scene.
/// </summary>
public partial class Rig : Camera3D
{
    public const string Hero = "hero";

    private struct Pose
    {
        public Vector3 Pos, Tgt, Up;
        public float Fov;
    }

    private static readonly Dictionary<string, float> Sides = new()
    {
        ["front"] = 0f, ["right"] = 90f, ["back"] = 180f, ["left"] = -90f,
    };

    public string View { get; private set; } = Hero;
    public bool Moving { get; private set; }
    public float Orbit;                     // degrees the walk round has carried the camera, anticlockwise from above
    public float OrbitGoal;
    public float Shake;

    private readonly Dictionary<string, Pose> _views = new();
    private Vector3 _heroPos, _heroTgt;
    private float _heroFov = 23f;
    private Pose _a, _cur;
    private float _t = 1f, _dur = 1f, _time;

    public static float FovOf(float lensMm) =>
        Mathf.RadToDeg(2f * Mathf.Atan(10.125f / lensMm));   // 36 mm wide sensor, 16:9

    public void AddView(string name, Vector3 pos, Vector3 tgt, float lensMm, Vector3? up = null) =>
        _views[name] = new Pose { Pos = pos, Tgt = tgt, Fov = FovOf(lensMm), Up = up ?? Vector3.Up };

    public void SetHero(Vector3 pos, Vector3 tgt, float lensMm)
    {
        _heroPos = pos;
        _heroTgt = tgt;
        _heroFov = FovOf(lensMm);
        _cur = PoseOf(Hero);
        Use(_cur);
    }

    /// <summary>Changes where the whole-casket view stands, without moving the camera now.</summary>
    public void MoveHero(Vector3 pos, Vector3 tgt, float lensMm)
    {
        _heroPos = pos;
        _heroTgt = tgt;
        _heroFov = FovOf(lensMm);
    }

    private Pose PoseOf(string name)
    {
        if (name != Hero)
            return _views[name];
        var off = (_heroPos - _heroTgt).Rotated(Vector3.Up, Mathf.DegToRad(Orbit));
        return new Pose { Pos = _heroTgt + off, Tgt = _heroTgt, Fov = _heroFov, Up = Vector3.Up };
    }

    public void Go(string name, float dur = 1.4f)
    {
        if (name != Hero && !_views.ContainsKey(name))
            return;
        _a = _cur;
        View = name;
        _t = 0f;
        _dur = Mathf.Max(dur, 0.01f);
        Moving = true;
    }

    /// <summary>The side of the casket the walk round has brought the camera before.</summary>
    public string Facing()
    {
        float a = Mathf.Wrap(Orbit, -180f, 180f);
        string best = "front";
        float bestD = 999f;
        foreach (var (side, deg) in Sides)
        {
            float d = Mathf.Abs(Mathf.Wrap(a - deg, -180f, 180f));
            if (d < bestD)
            {
                bestD = d;
                best = side;
            }
        }
        return best;
    }

    /// <summary>Stand before a side: used when stepping back from it.</summary>
    public void StandBefore(string side)
    {
        if (!Sides.TryGetValue(side, out float goal))
            return;
        OrbitGoal = Orbit + Mathf.Wrap(goal - Orbit, -180f, 180f);
        if (View != Hero)
            Orbit = OrbitGoal;
    }

    public void Walk(float deg) => OrbitGoal += deg;

    private void Use(Pose p)
    {
        var pos = p.Pos;
        if (Shake > 0.00001f)
            pos += new Vector3(Mathf.Sin(_time * 71f), Mathf.Sin(_time * 93f + 1.3f), Mathf.Sin(_time * 57f + 2.1f)) * Shake;
        LookAtFromPosition(pos, p.Tgt, p.Up);
        Fov = p.Fov;
    }

    public override void _Process(double delta)
    {
        float dt = (float)delta;
        _time += dt;
        Shake *= Mathf.Exp(-dt * 7f);
        Orbit = Mathf.Lerp(Orbit, OrbitGoal, 1f - Mathf.Exp(-dt * 9f));
        var b = PoseOf(View);
        if (_t < 1f)
        {
            _t = Mathf.Min(1f, _t + dt / _dur);
            float k = _t * _t * _t * (_t * (6f * _t - 15f) + 10f);
            _cur = new Pose
            {
                Pos = _a.Pos.Lerp(b.Pos, k), Tgt = _a.Tgt.Lerp(b.Tgt, k),
                Fov = Mathf.Lerp(_a.Fov, b.Fov, k), Up = _a.Up.Slerp(b.Up, k).Normalized(),
            };
            if (_t >= 1f)
                Moving = false;
        }
        else
        {
            _cur = b;
        }
        Use(_cur);
    }
}
