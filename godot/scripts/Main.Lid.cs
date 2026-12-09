using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

/// <summary>
/// The lid: a steel ball in a ring maze under glass. The tray tips the way it is dragged, on two sprung
/// axes, and the ball is a rigid sphere rolling under gravity with real collisions against the walls, the
/// posts at their ends and the spokes between the rings. The numbers are the browser game's and the Unreal
/// build's. When the ball drops through the middle it rolls on inside the casket and springs the two doors
/// on the back.
/// </summary>
public partial class Main
{
    private const double MazeStep = 1.0 / 480.0;
    private const double MazeGravity = 9.81 * 5.0 / 7.0;       // a solid ball rolling without slipping
    private const double TiltAsk = 0.1;                        // the tilt the hand asks for at full drag, radians
    private const double TiltHandK = 240.0, TiltHandC = 24.0, TiltSpringK = 70.0, TiltDamping = 9.0;
    private const double BallBounce = 0.34;
    private const float TiltReach = 0.035f;                    // metres of drag across the glass for full tilt

    private class Maze
    {
        public double BallR, HoleR, OuterR, WallHalf, PostR, MaxTilt, GlassR;
        public float GlassY;
        public Vector3 Pivot;
        public double[][] Arcs;         // radius, middle angle, half width (degrees)
        public double[][] Posts;        // x, y
        public double[][] Spokes;       // x0, y0, x1, y1
        public double Px, Py, Vx, Vy;   // the ball, in the tray's plane: x and y as in the Blender scene
        public double Tx, Ty, TVx, TVy; // the tray's tilt and how fast it is tipping
        public double AskX, AskY;       // the tilt the hand asks for
        public bool Held, Auto, Dropped, Sunk;
        public double DropT, DropX, DropY, Clock, LastHit, Speed;
        public int Hits;
    }

    private Maze _maze;
    private Node3D _trayPart, _ballPart;
    private Basis _ballSpin = Basis.Identity;
    private AudioStreamPlayer _roll;
    private readonly Mech[] _backDoors = new Mech[2];

    private void BuildLid()
    {
        var d = Stage.Data.GetProperty("maze");
        double[][] rows(string key) => d.GetProperty(key).EnumerateArray()
            .Select(r => r.EnumerateArray().Select(v => v.GetDouble()).ToArray()).ToArray();
        var start = d.GetProperty("ball_start");
        var glass = d.GetProperty("glass");
        _maze = new Maze
        {
            BallR = Stage.Num(d, "ball_r", 0.0052), HoleR = Stage.Num(d, "hole_r", 0.0095), OuterR = Stage.Num(d, "outer_r", 0.112),
            WallHalf = Stage.Num(d, "wall_half", 0.001), PostR = Stage.Num(d, "post_r", 0.0016), MaxTilt = Stage.Num(d, "max_tilt", 0.08),
            GlassR = Stage.Num(glass, "r", 0.117), GlassY = (float)Stage.Num(glass, "z", 0.3704),
            Pivot = Stage.B2G(d.GetProperty("pivot")),
            Arcs = rows("arcs"), Posts = rows("posts"), Spokes = rows("spokes"),
            Px = start[0].GetDouble(), Py = start[1].GetDouble(),
        };
        _trayPart = Interact.MakePart(Stage, _maze.Pivot, Stage.MeshList("Maze_Plate", "Maze_Walls", "Maze_Posts", "Maze_Goal"));
        _ballPart = Interact.MakePart(Stage, _maze.Pivot + new Vector3((float)_maze.Px, (float)_maze.BallR, -(float)_maze.Py),
            Stage.MeshList("Maze_Ball"));

        Rig.AddView("maze", Stage.B2G(0.0, -0.33, 0.93), Stage.B2G(0.0, -0.012, 0.35), 50f);
        _grips.Add(new TiltGrip { Game = this });
        _steps.Add(() =>
        {
            StepMaze();
            StepMaze();
        });
        _frame.Add(PoseMaze);

        // from the wider view of the top, a click on the glass leans over it
        float r = (float)_maze.GlassR;
        var glassBox = new Aabb(new Vector3(-r, _maze.GlassY - 0.03f, -r), new Vector3(2f * r, 0.035f, 2f * r));
        _spots.Add(new Spot { Views = new[] { "top" }, On = () => !_maze.Dropped, Box = () => glassBox, Do = () => Go("maze", 1.2f) });

        if (_snd.TryGetValue("ball_roll", out var roll) && roll != null)
        {
            _roll = new AudioStreamPlayer { Stream = roll, VolumeDb = -80f };
            AddChild(_roll);
            _roll.Finished += () => _roll.Play();
            _roll.Play();
        }

        BuildBackDoors();
    }

    /// <summary>The tray, taken hold of through the glass: drag the way the ball should roll.</summary>
    private class TiltGrip : IGrip
    {
        public Main Game;
        public string[] Views { get; } = { "maze" };
        private Vector3 _from;

        private Vector3? OnGlass(Vector3 o, Vector3 d)
        {
            var m = Game._maze;
            if (d.Y > -0.05f)
                return null;
            return o + d * ((m.GlassY - o.Y) / d.Y);
        }

        public bool Pick(Vector3 o, Vector3 d)
        {
            var m = Game._maze;
            return !m.Dropped && OnGlass(o, d) is Vector3 p
                && new Vector2(p.X - m.Pivot.X, p.Z - m.Pivot.Z).Length() < m.GlassR;
        }

        public void Grab(Vector3 o, Vector3 d)
        {
            var m = Game._maze;
            _from = OnGlass(o, d) ?? m.Pivot;
            m.Held = true;
            m.AskX = m.AskY = 0.0;
            if (Game._flags.Add("mazeTouched"))
                Game.Hud.Caption("The tray tips under your finger. The ball is steel, and heavy.");
        }

        public void Drag(Vector3 o, Vector3 d)
        {
            if (OnGlass(o, d) is not Vector3 p)
                return;
            // the scene's x is the game's x; the scene's y runs away from the viewer, the game's -z
            var push = new Vector2(p.X - _from.X, -(p.Z - _from.Z)) / TiltReach;
            if (push.Length() > 1f)
                push = push.Normalized();
            Game._maze.AskX = push.X * TiltAsk;
            Game._maze.AskY = push.Y * TiltAsk;
        }

        public void Release() => Game._maze.Held = false;

        public void Apply()
        {
        }
    }

    // ------------------------------------------------------------------------------------------ physics
    private void StepMaze()
    {
        var m = _maze;
        const double dt = MazeStep;
        if (m.Auto && !m.Dropped)
            (m.AskX, m.AskY) = Steer(m);
        bool driven = (m.Held || m.Auto) && !m.Dropped;
        double fx = -TiltSpringK * m.Tx - TiltDamping * m.TVx;
        double fy = -TiltSpringK * m.Ty - TiltDamping * m.TVy;
        if (driven)
        {
            fx += TiltHandK * (m.AskX - m.Tx) - TiltHandC * m.TVx;
            fy += TiltHandK * (m.AskY - m.Ty) - TiltHandC * m.TVy;
        }
        m.TVx += fx * dt;
        m.TVy += fy * dt;
        m.Tx += m.TVx * dt;
        m.Ty += m.TVy * dt;
        double tilt = Math.Sqrt(m.Tx * m.Tx + m.Ty * m.Ty);
        if (tilt > m.MaxTilt)
        {
            m.Tx *= m.MaxTilt / tilt;
            m.Ty *= m.MaxTilt / tilt;
        }
        if (m.Dropped)
        {
            m.Speed = 0.0;
            return;
        }

        m.Vx += MazeGravity * Math.Sin(m.Tx) * dt;
        m.Vy += MazeGravity * Math.Sin(m.Ty) * dt;
        double sp = Math.Sqrt(m.Vx * m.Vx + m.Vy * m.Vy);
        if (sp > 1e-9)
        {
            double dec = Math.Min(sp, (0.012 + 0.25 * sp) * dt);        // rolling resistance
            m.Vx *= (sp - dec) / sp;
            m.Vy *= (sp - dec) / sp;
        }
        m.Px += m.Vx * dt;
        m.Py += m.Vy * dt;
        Collide(m);
        m.Clock += dt;
        m.Speed = Math.Sqrt(m.Vx * m.Vx + m.Vy * m.Vy);
        if (Math.Sqrt(m.Px * m.Px + m.Py * m.Py) < m.HoleR - 0.003)
        {
            m.Dropped = true;
            m.Held = false;
            m.DropX = m.Px;
            m.DropY = m.Py;
            DropBall();
        }
    }

    private void Bounce(Maze m, double nx, double ny)
    {
        double vn = m.Vx * nx + m.Vy * ny;
        if (vn >= 0.0)
            return;
        m.Vx -= (1.0 + BallBounce) * vn * nx;
        m.Vy -= (1.0 + BallBounce) * vn * ny;
        if (vn < -0.035 && m.Clock - m.LastHit > 0.05)
        {
            m.LastHit = m.Clock;
            m.Hits++;
            Play("ball_hit", Mathf.Clamp((float)(-vn * 2.6), 0.03f, 1f), (float)GD.RandRange(0.92, 1.12));
        }
    }

    private void Collide(Maze m)
    {
        double rho = Math.Sqrt(m.Px * m.Px + m.Py * m.Py);
        double lim = m.OuterR - m.BallR;
        if (rho > lim)
        {
            double nx = -m.Px / rho, ny = -m.Py / rho;
            m.Px = -nx * lim;
            m.Py = -ny * lim;
            Bounce(m, nx, ny);
        }
        double reach = m.BallR + m.WallHalf;
        foreach (var a in m.Arcs)
        {
            rho = Math.Sqrt(m.Px * m.Px + m.Py * m.Py);
            if (Math.Abs(rho - a[0]) >= reach || rho <= 1e-4)
                continue;
            double ang = Mathf.RadToDeg(Math.Atan2(m.Py, m.Px));
            if (Math.Abs(Mathf.Wrap(ang - a[1], -180.0, 180.0)) >= a[2])
                continue;
            double nx, ny;
            if (rho > a[0])
            {
                (nx, ny) = (m.Px / rho, m.Py / rho);
                (m.Px, m.Py) = (nx * (a[0] + reach), ny * (a[0] + reach));
            }
            else
            {
                (nx, ny) = (-m.Px / rho, -m.Py / rho);
                (m.Px, m.Py) = (nx * (reach - a[0]), ny * (reach - a[0]));
            }
            Bounce(m, nx, ny);
        }
        double pr = m.BallR + m.PostR;
        foreach (var q in m.Posts)
        {
            double dx = m.Px - q[0], dy = m.Py - q[1];
            double dist = Math.Sqrt(dx * dx + dy * dy);
            if (dist <= 1e-5 || dist >= pr)
                continue;
            double nx = dx / dist, ny = dy / dist;
            (m.Px, m.Py) = (q[0] + nx * pr, q[1] + ny * pr);
            Bounce(m, nx, ny);
        }
        foreach (var s in m.Spokes)
        {
            double ex = s[2] - s[0], ey = s[3] - s[1];
            double t = Math.Clamp(((m.Px - s[0]) * ex + (m.Py - s[1]) * ey) / (ex * ex + ey * ey), 0.0, 1.0);
            double cx = s[0] + ex * t, cy = s[1] + ey * t;
            double dx = m.Px - cx, dy = m.Py - cy;
            double dist = Math.Sqrt(dx * dx + dy * dy);
            if (dist <= 1e-5 || dist >= reach)
                continue;
            double nx = dx / dist, ny = dy / dist;
            (m.Px, m.Py) = (cx + nx * reach, cy + ny * reach);
            Bounce(m, nx, ny);
        }
    }

    // --------------------------------------------------------------------------------------------- pose
    private void PoseMaze()
    {
        var m = _maze;
        // the tray's normal leans the way the ball is to roll
        var up = new Vector3((float)Math.Tan(m.Tx), 1f, -(float)Math.Tan(m.Ty)).Normalized();
        var right = (Vector3.Right - up * up.X).Normalized();
        var tray = new Basis(right, up, right.Cross(up));
        _trayPart.Basis = tray;

        float dt = (float)GetProcessDeltaTime();
        Vector3 local;
        float scale = 1f;
        if (m.Dropped)
        {
            m.DropT += dt;
            float k = Mathf.Clamp((float)(m.DropT / 0.28), 0f, 1f);
            local = new Vector3((float)m.DropX * (1f - k), (float)m.BallR - 0.016f * k * k, -(float)m.DropY * (1f - k));
            scale = 1f - 0.3f * k;
            if (k >= 1f && !m.Sunk)
            {
                m.Sunk = true;
                _ballPart.Visible = false;
            }
        }
        else
        {
            local = new Vector3((float)m.Px, (float)m.BallR, -(float)m.Py);
            var v = new Vector3((float)m.Vx, 0f, -(float)m.Vy);
            if (v.Length() > 1e-4f)
                _ballSpin = new Basis(Vector3.Up.Cross(v).Normalized(), v.Length() * dt / (float)m.BallR) * _ballSpin;
        }
        _ballPart.Transform = new Transform3D((tray * _ballSpin).Orthonormalized().Scaled(Vector3.One * scale), _maze.Pivot + tray * local);

        if (_roll != null)
        {
            float vol = m.Dropped ? 0.001f : Mathf.Clamp((float)m.Speed * 2.4f, 0.001f, 0.5f);
            _roll.VolumeDb = Mathf.LinearToDb(vol);
            _roll.PitchScale = Mathf.Clamp(0.75f + (float)m.Speed * 1.6f, 0.6f, 1.7f);
        }
    }

    // ---------------------------------------------------------------------------------------- the drop
    private async void DropBall()
    {
        _flags.Add("maze");
        _held = null;
        Play("ball_hit", 1f, 0.9f);
        await Wait(0.34);
        // the ball rolls on, down through the walls
        for (int i = 0; i < 7; i++)
        {
            Play("ball_hit", 0.5f - i * 0.05f, 0.96f - i * 0.04f);
            Play("drawer_thunk", 0.12f - i * 0.008f, 1.5f - i * 0.05f);
            await Wait(0.16 + i * 0.012);
        }
        Hud.Caption("The ball drops, and rolls on, somewhere inside the walls.", 4.5);
        Go("back", 2.0f);
        await Wait(2.2);
        Play("solve_clunk", 0.8f);
        Rig.Shake = 0.0012f;
        await Wait(0.3);
        _backDoors[0].Unlock();
        Play("whoosh", 0.5f);
        await Wait(0.18);
        _backDoors[1].Unlock();
        await Wait(1.3);
        _flags.Add("backOpen");
        Hud.Caption("It struck something. On the far side, two doors spring apart.", 8.0);
        if (Rig.View == "back")
            Go("train", 1.8f);
        _hintLevel = 0;
    }

    private void BuildBackDoors()
    {
        var back = Stage.Data.GetProperty("back");
        var hinges = back.GetProperty("hinges");
        var swing = back.GetProperty("door_swing");
        int i = 0;
        // seen from behind, L hangs on the viewer's left and R on the right; each swings out and away from the other
        foreach (var (side, turn) in new[] { ("L", -1f), ("R", 1f) })
        {
            var part = Interact.MakePart(Stage, Stage.B2G(hinges.GetProperty(side)), Stage.MeshList(
                $"Back_Door{side}_Panel", $"Back_Door{side}_Mould", $"Back_Door{side}_Lining", $"Back_Door{side}_Brass"));
            var mech = AddMech(new Mech
            {
                MinX = swing[0].GetDouble(), MaxX = swing[1].GetDouble(), SpringK = 15.0, SpringRest = swing[2].GetDouble(),
                Damping = 3.4 + (turn > 0f ? 0.5 : 0.0), Restitution = 0.3, BounceMin = 0.3, Locked = true,
            });
            mech.Limit += (sp, _) => Play("drawer_thunk", Mathf.Clamp((float)sp * 0.4f, 0.1f, 0.7f));
            _frame.Add(() => part.Basis = new Basis(Vector3.Up, turn * (float)mech.X));
            _backDoors[i++] = mech;
        }
        // the crank the player has still to fit is not on the first wheel yet
        foreach (var (name, mesh) in Stage.Meshes)
            if (name.StartsWith("TrainCrank_"))
                mesh.Visible = false;
        // the polished plate behind the doors throws the carried lamp straight back: turn it down there
        _frame.Add(() =>
        {
            float want = Rig.View is "back" or "train" && _backDoors[0].X > 0.3 ? 0.1f : 0.6f;
            _lamp.LightEnergy = Mathf.Lerp(_lamp.LightEnergy, want, 1f - Mathf.Exp(-4f * (float)GetProcessDeltaTime()));
        });
    }

    // -------------------------------------------------------------------------------------- for testing
    /// <summary>
    /// A player for the maze, for automated play-tests: where to tip the tray for this ball. It keeps no
    /// memory: it looks at which ring the ball must pass next, picks the gap it can reach without crossing
    /// a spoke, rolls there at a walking pace, and tips inward once the ball is in front of the gap.
    /// </summary>
    private static (double, double) Steer(Maze m, double pace = 0.09)
    {
        double rho = Math.Sqrt(m.Px * m.Px + m.Py * m.Py);
        if (rho < 1e-6)
            return (0.0, 0.0);
        double rx = m.Px / rho, ry = m.Py / rho, tx = -ry, ty = rx;       // outward, and anticlockwise
        double vt = m.Vx * tx + m.Vy * ty, vr = m.Vx * rx + m.Vy * ry;
        double mod(double a) => ((a % 360.0) + 360.0) % 360.0;
        var radii = m.Arcs.Select(a => a[0]).Distinct().OrderBy(r => r).Where(r => r < rho).ToArray();
        double ax, ay;
        if (radii.Length == 0)
        {
            double k = Math.Min(1.0, rho / 0.012);                         // inside the last ring: make for the hole
            ax = -rx * k - m.Vx * 4.0;
            ay = -ry * k - m.Vy * 4.0;
        }
        else
        {
            double ring = radii[^1];
            double th = mod(Mathf.RadToDeg(Math.Atan2(m.Py, m.Px)));
            var spans = m.Arcs.Where(a => a[0] == ring).Select(a => (from: mod(a[1] - a[2]), to: mod(a[1] + a[2]))).OrderBy(s => s.from).ToArray();
            var spokes = m.Spokes.Where(s => Math.Sqrt(s[0] * s[0] + s[1] * s[1]) < ring + 1e-3 && Math.Sqrt(s[2] * s[2] + s[3] * s[3]) > ring + 1e-3)
                .Select(s => mod(Mathf.RadToDeg(Math.Atan2(s[1], s[0])))).ToArray();
            (double arc, int dir, double half)? best = null;
            for (int i = 0; i < spans.Length; i++)
            {
                double width = mod(spans[(i + 1) % spans.Length].from - spans[i].to);
                double centre = mod(spans[i].to + width / 2.0);
                foreach (int dir in new[] { 1, -1 })
                {
                    double arc = mod((centre - th) * dir);
                    if (spokes.Any(s => mod((s - th) * dir) > 0.0 && mod((s - th) * dir) < arc))
                        continue;
                    if (best == null || arc < best.Value.arc)
                        best = (arc, dir, width / 2.0);
                }
            }
            if (best == null)
                return (0.0, 0.0);
            var (gapArc, gapDir, gapHalf) = best.Value;
            double margin = Mathf.RadToDeg((m.BallR + m.PostR + 0.0025) / ring);
            if (gapArc < gapHalf - margin || 360.0 - gapArc < gapHalf - margin)
            {
                double along = Math.Clamp(-vt * 8.0, -0.6, 0.6);          // in front of the gap: go in
                ax = -rx + tx * along;
                ay = -ry + ty * along;
            }
            else
            {
                double want = gapDir * Math.Min(pace, 2.5 * Mathf.DegToRad(gapArc) * rho);
                double along = Math.Clamp((want - vt) * 14.0, -1.0, 1.0);
                double inward = 0.3 + Math.Max(0.0, vr * 3.0);
                ax = tx * along - rx * inward;
                ay = ty * along - ry * inward;
            }
        }
        double n = Math.Sqrt(ax * ax + ay * ay);
        if (n > 1.0)
        {
            ax /= n;
            ay /= n;
        }
        return (ax * TiltAsk, ay * TiltAsk);
    }

    /// <summary>Lets the test player work the maze, or takes it away again.</summary>
    public void DebugMazeAuto(bool on) => _maze.Auto = on;

    public string DebugMaze() =>
        $"ball=({_maze.Px:0.0000},{_maze.Py:0.0000}) r={Math.Sqrt(_maze.Px * _maze.Px + _maze.Py * _maze.Py):0.0000} " +
        $"tilt=({_maze.Tx:0.000},{_maze.Ty:0.000}) hits={_maze.Hits} t={_maze.Clock:0.0} dropped={_maze.Dropped} " +
        $"doors={_backDoors[0].X:0.00}/{_backDoors[1].X:0.00}";
}
