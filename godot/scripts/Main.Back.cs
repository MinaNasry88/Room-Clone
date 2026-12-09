using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

/// <summary>
/// The back: a train of five wheels behind the two doors, with two missing. Each wheel's angle is its
/// neighbour's times the ratio of their teeth, so the teeth really mesh. A wheel taken in hand floats in
/// front of the train and is offered to a bare spindle: the right one drops in and turns a little to find
/// its neighbours' teeth, the small one spins free on the great wheel's spindle, and the great one jams on
/// its neighbours'. The first wheel turns under a finger against a ratchet.
///
/// Angles are radians, positive clockwise as the viewer at the back sees them.
/// </summary>
public partial class Main
{
    private static readonly string[] TrainViews = { "back", "train", "lift" };
    private static readonly Vector3 BackOut = Vector3.Forward;      // out of the back face
    private const string TrainOrder = "DAMBE";
    private const float HoldOut = 0.055f;                           // a held wheel floats this far in front of the train
    private const float SeatOut = 0.018f;                           // and comes this near before it drops on
    private const double RatchetBack = 0.3;                         // in teeth: how far the first wheel falls back on its pawl
    private const double TrainGive = 0.10;                          // how far the whole train stirs under a finger

    private class Wheel
    {
        public char Id;
        public int Teeth;
        public Vector3 Centre;
        public Node3D Part;
        public bool Placed, Driven;
        public double Th, Ph, Tg;       // angle; its offset from the angle its neighbour gives it; where that offset settles
        public string Item;             // the thing in the inventory that belongs here
        public float Reach;             // how near the pointer must come to a bare spindle
    }

    private readonly Dictionary<char, Wheel> _train = new();
    private Mech _trainD;
    private Node3D _pawlPart;
    private double _pawlA, _pawlV;
    private int _lastTooth;
    private bool _trainWhole;
    private TurnGrip _trainGrip;
    private Node3D _handPart;           // the tell-tale's hand: LOW with the lid down, HIGH with it wound up
    private bool _cranked, _armed, _wound;
    private double _crankPh, _windFrom, _progress, _shown;
    private float _flyEnd;
    private const double WindTurns = 3.4;
    private double _wholeAt, _stiffSaid = -100.0, _trainClock;

    private string _inHand;             // the wheel in the hand, by its inventory name
    private Wheel _handWheel;           // the part that shows it
    private float _handAmt, _handSpin;
    private bool _handLive;
    private Vector3 _handPos;

    private int _fly;                   // 0 none, 1 fits, 2 too small, 3 too large
    private Wheel _flyTo;
    private float _flyT, _flyDep0, _flySpin0, _flyTurn;
    private int _flyStage;
    private Vector3 _flyFlat;

    private static Basis TurnBack(double a) => new(BackOut, -(float)a);

    private bool AtTrain => TrainViews.Contains(Rig.View) && _flags.Contains("backOpen") && _inspectId == null;

    private void BuildTrain()
    {
        var train = Stage.Data.GetProperty("back").GetProperty("train");
        foreach (char id in TrainOrder)
        {
            var d = train.GetProperty(id.ToString());
            var meshes = Stage.Meshes.Where(kv => kv.Key.StartsWith($"Train_{id}_")).Select(kv => kv.Value).ToList();
            var w = new Wheel
            {
                Id = id, Teeth = d.GetProperty("teeth").GetInt32(), Centre = Stage.B2G(d.GetProperty("centre")),
                Placed = d.GetProperty("fitted").GetBoolean(),
            };
            w.Part = Interact.MakePart(Stage, w.Centre, meshes);
            w.Part.Visible = w.Placed;
            _train[id] = w;
        }
        (_train['A'].Item, _train['A'].Reach) = ("gear12", 0.025f);
        (_train['B'].Item, _train['B'].Reach) = ("gear24", 0.034f);

        // the first wheel under a finger: a detent at every ratchet tooth, and the pawl's line is raised behind it
        double pitch = Math.Tau / _train['D'].Teeth;
        _trainD = AddMech(new Mech
        {
            DetentPitch = pitch, DetentStrength = 70.0, Damping = 5.0, Friction = 0.6,
            MinX = -RatchetBack * pitch, Restitution = 0.1, BounceMin = 0.5,
            MaxLead = 0.5,          // a hand that turns it against its pawl is not held to account for it
        });
        _trainD.Notched += (i, sp) =>
        {
            if (i > _lastTooth)
            {
                Play("ratchet", 0.8f);
                _pawlV -= 9.0;
            }
            _lastTooth = i;
        };
        _trainD.Limit += (sp, _) => Play("drawer_thunk", 0.22f);
        _trainGrip = new TurnGrip { Part = _train['D'].Part, Mech = _trainD, Centre = _train['D'].Centre, Axis = BackOut, Outer = 0.033f, Views = TrainViews };
        _grips.Add(new GatedGrip
        {
            Inner = _trainGrip,
            On = () => AtTrain && _inHand == null && _fly == 0,
        });

        var pawlAt = Stage.B2G(Stage.Data.GetProperty("back").GetProperty("pawl"));
        _pawlPart = Interact.MakePart(Stage, pawlAt + BackOut * 0.0027f,
            Stage.Meshes.Where(kv => kv.Key.StartsWith("Train_Pawl_")).Select(kv => kv.Value).ToList());

        // the crank: a handle for the first wheel's square boss, carried until it is fitted
        var back = Stage.Data.GetProperty("back");
        _train['C'] = new Wheel
        {
            Id = 'C', Centre = _train['D'].Centre, Item = "crank", Reach = 0.024f,
            Part = Interact.MakePart(Stage, _train['D'].Centre,
                Stage.Meshes.Where(kv => kv.Key.StartsWith("TrainCrank_")).Select(kv => kv.Value).ToList()),
        };
        foreach (var mesh in _train['C'].Part.GetChildren().OfType<MeshInstance3D>())
            mesh.Visible = true;
        _train['C'].Part.Visible = false;

        // the tell-tale above the wheels: its hand swings from LOW to HIGH as the train is wound
        var handAt = Stage.B2G(back.GetProperty("hand").GetProperty("pivot"));
        _handPart = Interact.MakePart(Stage, handAt, Stage.MeshList("Train_Hand"));
        BuildTellTale();

        Rig.AddView("train", Stage.B2G(-0.03, 0.80, 0.30), Stage.B2G(0.0, 0.19, 0.228), 50f);

        // a bare spindle: a click says what is missing, or offers it the wheel in the hand
        foreach (char id in "ABC")
        {
            var w = _train[id];
            _spots.Add(new Spot
            {
                Views = TrainViews, First = true,
                On = () => AtTrain && !w.Placed && _fly == 0 && (_inHand == null ? w.Id != 'C' : Suits(w)),
                Box = () =>
                {
                    float r = _inHand != null ? w.Reach : 0.01f;
                    return new Aabb(w.Centre - new Vector3(r, r, 0.03f), new Vector3(2f * r, 2f * r, 0.06f));
                },
                Do = () =>
                {
                    if (_inHand == null)
                        Hud.Caption("A bare spindle. A wheel is missing here.", 5.0);
                    else
                        Offer(w);
                },
            });
        }
        _frame.Add(StepTrain);
    }

    // ------------------------------------------------------------------------------------ the tell-tale
    // The plate is silvered metal, the same as the ring of the hours, and its face is cut into it: a double
    // border, a scale of eleven marks along the hand's sweep, and LOW and HIGH at its two ends. The design
    // is drawn once, at the size and in the layout the plate's own UVs expect (the top 1024 x 327 of a
    // 1024 x 512 picture, as in T_BackPlates), and the etched shader reads it as a hollow in the metal.
    private const float TellPx = 1024f / 0.094f;        // pixels a metre: the plate is 94 mm wide

    private static Vector2[] Sweep(float cx, float cy, float rx, float ry, float from, float to, int n) =>
        Enumerable.Range(0, n + 1).Select(i =>
        {
            float a = Mathf.DegToRad(from + (to - from) * i / n);
            return new Vector2(cx + rx * Mathf.Cos(a), cy + ry * Mathf.Sin(a));
        }).ToArray();

    /// <summary>Engraver's capitals as strokes in a box one unit tall, y upward: advance, and the strokes.</summary>
    private static readonly Dictionary<char, (float Adv, Vector2[][] Lines)> Capitals = new()
    {
        ['L'] = (0.62f, new[] { new[] { new Vector2(0f, 1f), new Vector2(0f, 0f), new Vector2(0.52f, 0f) } }),
        ['O'] = (0.86f, new[] { Sweep(0.38f, 0.5f, 0.38f, 0.5f, 0f, 360f, 40) }),
        ['W'] = (1.10f, new[] { new[] { new Vector2(0f, 1f), new Vector2(0.25f, 0f), new Vector2(0.5f, 0.8f), new Vector2(0.75f, 0f), new Vector2(1f, 1f) } }),
        ['H'] = (0.76f, new[]
        {
            new[] { new Vector2(0f, 0f), new Vector2(0f, 1f) }, new[] { new Vector2(0.62f, 0f), new Vector2(0.62f, 1f) },
            new[] { new Vector2(0f, 0.52f), new Vector2(0.62f, 0.52f) },
        }),
        ['I'] = (0.22f, new[] { new[] { new Vector2(0.05f, 0f), new Vector2(0.05f, 1f) } }),
        ['G'] = (0.90f, new[]
        {
            Sweep(0.42f, 0.5f, 0.42f, 0.5f, 48f, 330f, 32).Concat(new[] { new Vector2(0.784f, 0.47f), new Vector2(0.47f, 0.47f) }).ToArray(),
        }),
    };

    private static void Stroke(CanvasItem c, IReadOnlyList<Vector2> pts, float width)
    {
        for (int i = 0; i < pts.Count; i++)
        {
            c.DrawCircle(pts[i], width / 2f, Colors.White);         // round ends and round joins
            if (i > 0)
                c.DrawLine(pts[i - 1], pts[i], Colors.White, width);
        }
    }

    private static void Engrave(CanvasItem c, string text, float cx, float baseY, float h)
    {
        const float spacing = 0.12f;
        float x = cx - (text.Sum(ch => Capitals[ch].Adv + spacing) - 0.14f - spacing) * h / 2f;
        foreach (char ch in text)
        {
            var (adv, lines) = Capitals[ch];
            foreach (var line in lines)
                Stroke(c, line.Select(p => new Vector2(x + p.X * h, baseY - p.Y * h)).ToArray(), h * 0.17f);
            x += (adv + spacing) * h;
        }
    }

    private static void DrawTellTale(CanvasItem c)
    {
        const float w = 1024f, h = 0.030f * TellPx;
        float cx = w / 2f, cy = h - 0.0025f * TellPx;               // the hand's pivot
        float r = 0.0200f * TellPx, band = 0.0020f * TellPx;
        Vector2 at(float a, float rad) => new(cx + rad * Mathf.Sin(a), cy - rad * Mathf.Cos(a));    // a: clockwise from up

        c.DrawRect(new Rect2(9f, 9f, w - 18f, h - 18f), Colors.White, false, 6f);
        c.DrawRect(new Rect2(21f, 21f, w - 42f, h - 42f), Colors.White, false, 3.6f);

        // the scale: two arcs a little apart, a mark every fifth of a radian between them, the ends and the
        // middle standing proud
        const int steps = 60;
        Stroke(c, Enumerable.Range(0, steps + 1).Select(i => at(-1f + 2f * i / steps, r)).ToArray(), 6.5f);
        Stroke(c, Enumerable.Range(0, steps + 1).Select(i => at(-1f + 2f * i / steps, r + band)).ToArray(), 4.6f);
        for (int i = 0; i <= 10; i++)
        {
            bool major = i % 5 == 0;
            float a = -1f + i * 0.2f;
            Stroke(c, new[] { at(a, r), at(a, r + band + (major ? 0.0017f * TellPx : 0f)) }, major ? 8.5f : 5.4f);
        }
        Engrave(c, "LOW", cx - 0.0335f * TellPx, cy - 0.0030f * TellPx, 0.0050f * TellPx);
        Engrave(c, "HIGH", cx + 0.0335f * TellPx, cy - 0.0030f * TellPx, 0.0050f * TellPx);
    }

    private async void BuildTellTale()
    {
        if (!Stage.Meshes.TryGetValue("Back_TellTale", out var plate))
            return;
        var size = new Vector2I(1024, 512);
        var vp = new SubViewport
        {
            Size = size, Disable3D = true, TransparentBg = false, Msaa2D = Viewport.Msaa.Msaa4X,
            RenderTargetUpdateMode = SubViewport.UpdateMode.Once,
        };
        vp.AddChild(new ColorRect { Color = Colors.Black, Size = size });
        var art = new Node2D();
        art.Draw += () => DrawTellTale(art);
        vp.AddChild(art);
        AddChild(vp);
        // the picture is taken once it has been drawn, and given mipmaps so its fine lines hold at a distance
        for (int i = 0; i < 2; i++)
            await ToSignal(RenderingServer.Singleton, RenderingServerInstance.SignalName.FramePostDraw);
        var img = vp.GetTexture().GetImage();
        img.GenerateMipmaps();
        vp.QueueFree();

        var face = new ShaderMaterial { Shader = GD.Load<Shader>("res://shaders/etched.gdshader") };
        if (Stage.Materials.GetValueOrDefault("M_Silvered") is ShaderMaterial silver)
            foreach (string p in new[] { "albedo_tex", "rough_tex", "normal_tex", "metal_tex", "tint", "rough_mul", "normal_strength" })
                face.SetShaderParameter(p, silver.GetShaderParameter(p));
        face.SetShaderParameter("mask", ImageTexture.CreateFromImage(img));
        face.SetShaderParameter("mask_px", new Vector2(size.X, size.Y));
        face.SetShaderParameter("grain", new Vector2(0.6f, 0.6f));
        face.SetShaderParameter("tint", new Vector3(1.0f, 0.94f, 0.84f));     // a little warm, against the moonlight
        plate.MaterialOverride = face;
    }

    /// <summary>A grip that only answers while something else allows it.</summary>
    private class GatedGrip : IGrip
    {
        public IGrip Inner;
        public Func<bool> On;
        public string[] Views => Inner.Views;
        public bool Pick(Vector3 o, Vector3 d) => On() && Inner.Pick(o, d);
        public void Grab(Vector3 o, Vector3 d) => Inner.Grab(o, d);
        public void Drag(Vector3 o, Vector3 d) => Inner.Drag(o, d);
        public void Release() => Inner.Release();
        public void Apply() => Inner.Apply();
    }

    // -------------------------------------------------------------------------------------- in the hand
    /// <summary>Takes a wheel from the inventory into the hand, or puts it away again.</summary>
    public bool TakeInHand(string item)
    {
        var w = _train.Values.FirstOrDefault(x => x.Item == item);
        if (w == null || w.Placed || !AtTrain || _fly != 0 || !Hud.HasItem(item))
            return false;
        if (_inHand != null)
        {
            Hud.SetActive(_inHand, false);
            _handWheel.Part.Visible = false;
            _handWheel.Part.Scale = Vector3.One;
        }
        if (_inHand == item)
        {
            _inHand = null;
            _handWheel = null;
            return true;
        }
        _inHand = item;
        _handWheel = w;
        _handAmt = 0f;
        _handLive = false;
        if (_lensOn)
            ToggleLens();
        Hud.SetActive(item, true);
        Play("pickup", 0.45f, 1.3f);
        return true;
    }

    private Vector3? PointerOnTrain(float depth)
    {
        var (o, d) = Ray(_pointer);
        float den = d.Dot(BackOut);
        if (Mathf.Abs(den) < 1e-4f)
            return null;
        float k = (depth - (o - _train['D'].Centre).Dot(BackOut)) / den;
        return k > 0f ? o + d * k : null;
    }

    /// <summary>A wheel may be offered to either bare spindle; the crank only to the first wheel's boss.</summary>
    private bool Suits(Wheel at) => (at.Id == 'C') == (_inHand == "crank");

    private Wheel SpindleUnder()
    {
        if (PointerOnTrain(0f) is not Vector3 p)
            return null;
        return _train.Values.FirstOrDefault(w => w.Item != null && !w.Placed && Suits(w) && p.DistanceTo(w.Centre) < w.Reach);
    }

    private void HoldWheel(float dt)
    {
        bool want = _inHand != null && AtTrain;
        _handAmt = Mathf.Lerp(_handAmt, want ? 1f : 0f, 1f - Mathf.Exp(-10f * dt));
        if (_fly != 0 || _handWheel == null)
            return;
        var part = _handWheel.Part;
        if (_handAmt <= 0.02f)
        {
            part.Visible = false;
            _handLive = false;
            return;
        }
        var a = _train['A'].Centre;
        var b = _train['B'].Centre;
        var tgt = _handLive ? _handPos : (a + b) * 0.5f + BackOut * HoldOut + Vector3.Up * 0.05f;
        if (PointerOnTrain(HoldOut) is Vector3 p)
            tgt = p;
        if (SpindleUnder() is Wheel over)
            tgt = over.Centre + BackOut * HoldOut;          // the wheel is drawn to a bare spindle
        _handPos = _handLive ? _handPos.Lerp(tgt, 1f - Mathf.Exp(-14f * dt)) : tgt;
        _handLive = true;
        _handSpin += dt * 0.6f;
        part.Transform = new Transform3D(TurnBack(_handSpin).Scaled(Vector3.One * _handAmt), _handPos);
        part.Visible = true;
    }

    // ---------------------------------------------------------------------------------------- offering
    private void Offer(Wheel at)
    {
        if (_fly != 0 || _handWheel == null || at.Placed || !Suits(at))
            return;
        _flyTo = at;
        _flyT = 0f;
        _flyStage = 0;
        _flyTurn = 0f;
        _flySpin0 = _handSpin;
        _flyDep0 = (_handPos - at.Centre).Dot(BackOut);
        _flyFlat = _handPos - BackOut * _flyDep0;
        _fly = at.Item == _inHand ? 1 : _handWheel.Teeth < at.Teeth ? 2 : 3;
        // the socket is square: the crank comes round to the nearest quarter of the boss
        double x = _trainD.X;
        _flyEnd = (float)(x + Math.Round((_handSpin + 1.2 - x) / (Math.PI / 2.0)) * (Math.PI / 2.0));
        Play("whoosh", 0.3f, 1.35f);
    }

    private static float Ease(float t)
    {
        t = Mathf.Clamp(t, 0f, 1f);
        return t < 0.5f ? 2f * t * t : 1f - 2f * (1f - t) * (1f - t);
    }

    private void FlyWheel(float dt)
    {
        if (_fly == 0 || _handWheel == null)
            return;
        _flyT += dt;
        float u = Ease(_flyT / 0.4f);
        float dep = Mathf.Lerp(_flyDep0, SeatOut, u);
        float ang = _handWheel.Id == 'C' ? Mathf.Lerp(_flySpin0, _flyEnd, u) : _flySpin0 + u * 2f;
        bool done;
        if (_fly == 1)
        {
            if (_flyT > 0.4f)
            {
                float k = Mathf.Clamp((_flyT - 0.4f) / 0.22f, 0f, 1f);
                dep = SeatOut * (1f - k * k);
            }
            done = _flyT >= 0.62f;
        }
        else if (_fly == 2)
        {
            // too small: it drops on, spins free, touches nothing, and comes back to the hand
            if (_flyT > 0.4f)
            {
                float k = Mathf.Clamp((_flyT - 0.4f) / 0.22f, 0f, 1f);
                dep = SeatOut * (1f - k * k);
            }
            if (_flyT > 0.62f)
            {
                if (_flyStage == 0)
                {
                    _flyStage = 1;
                    Play("leaf_tick", 0.7f, 0.8f);
                    Hud.Caption("Too small. It turns on the spindle and touches nothing.", 6.0);
                }
                float s = Mathf.Clamp((_flyT - 0.62f) / 1.08f, 0f, 1f);
                _flyTurn += dt * 11f * (1f - s) * (1f - s);
            }
            ang += _flyTurn;
            if (_flyT > 1.7f)
                dep = HoldOut * Ease((_flyT - 1.7f) / 0.35f);
            done = _flyT >= 2.05f;
        }
        else
        {
            // too large: its teeth land on its neighbours', it rattles there, and comes back to the hand
            if (_flyT > 0.4f)
            {
                float k = Mathf.Clamp((_flyT - 0.4f) / 0.16f, 0f, 1f);
                dep = Mathf.Lerp(SeatOut, 0.0052f, k * k);
            }
            if (_flyT > 0.56f)
            {
                if (_flyStage == 0)
                {
                    _flyStage = 1;
                    Play("ball_hit", 0.8f, 0.7f);
                    Hud.Caption("Too large. Its teeth jam against the wheels either side.", 6.0);
                }
                if (_flyStage == 1 && _flyT > 0.8f)
                {
                    _flyStage = 2;
                    Play("ball_hit", 0.45f, 0.62f);
                }
                float s = Mathf.Clamp((_flyT - 0.56f) / 0.69f, 0f, 1f);
                dep = 0.0052f + 0.0014f * Mathf.Abs(Mathf.Sin((_flyT - 0.56f) * 13f)) * (1f - s) * (1f - s);
                ang += 0.035f * Mathf.Sin((_flyT - 0.56f) * 31f) * (1f - s);
            }
            if (_flyT > 1.25f)
                dep = Mathf.Lerp(0.0052f, HoldOut, Ease((_flyT - 1.25f) / 0.35f));
            done = _flyT >= 1.6f;
        }

        var pos = _flyFlat.Lerp(_flyTo.Centre, u) + BackOut * dep;
        _handWheel.Part.Transform = new Transform3D(TurnBack(ang), pos);
        _handWheel.Part.Visible = true;
        _handPos = pos;
        if (!done)
            return;
        _handSpin = ang;
        int kind = _fly;
        _fly = 0;
        if (kind != 1)
        {
            _handLive = true;           // back in the hand
            return;
        }
        var w = _handWheel;
        w.Part.Position = w.Centre;
        w.Th = ang;
        w.Placed = true;
        Play("wheel_seat", 0.9f);
        string item = _inHand;
        _inHand = null;
        _handWheel = null;
        _handAmt = 0f;
        _handLive = false;
        Hud.RemoveItem(item);
        if (w.Id == 'C')
            CrankSeated(ang);
        else
            WheelSeated(w);
    }

    private void CrankSeated(double ang)
    {
        _crankPh = ang - _trainD.X;
        _cranked = true;
        _trainGrip.Outer = 0.063f;      // the whole sweep of the handle takes hold of the wheel now
        _flags.Add("cranked");
        _hintLevel = 0;
        int placed = (_train['A'].Placed ? 1 : 0) + (_train['B'].Placed ? 1 : 0);
        Hud.Caption(placed switch
        {
            2 => "The crank sits home on its square. Wind it: round and round.",
            1 => "The crank turns the first wheel, but the train is still broken: one spindle stands bare.",
            _ => "The crank turns the first wheel, but the train is broken in two places.",
        }, 8.0);
    }

    private async void WheelSeated(Wheel w)
    {
        _flags.Add(w.Id == 'A' ? "placed12" : "placed24");
        _hintLevel = 0;
        if (_train['A'].Placed && _train['B'].Placed)
        {
            await Wait(0.9);
            _flags.Add("train");
            Hud.Caption(_cranked
                ? "The train is whole. Now wind the crank: round and round."
                : "The train is whole. It wants only a hand to drive it.", 8.0);
        }
        else
            Hud.Caption(w.Id == 'A'
                ? "The small wheel drops home, and its teeth find their neighbours."
                : "The great wheel drops home, and its teeth find their neighbours.", 6.0);
    }

    // -------------------------------------------------------------------------------------- kinematics
    private void StepTrain()
    {
        float dt = Mathf.Clamp((float)GetProcessDeltaTime(), 0f, 0.05f);
        _trainClock += dt;
        if (_inHand != null && !Hud.HasItem(_inHand))
            _inHand = null;
        HoldWheel(dt);
        FlyWheel(dt);

        // the ratchet: once the wheel is near a tooth it cannot fall back past that line
        double pitch = _trainD.DetentPitch;
        double x = _trainD.X;
        double line = (_trainD.Idx - RatchetBack) * pitch;
        if (x >= line && line > _trainD.MinX)
            _trainD.MinX = line;
        if (_train['A'].Placed && _train['B'].Placed)
        {
            if (!_trainWhole)
            {
                _trainWhole = true;
                _wholeAt = _trainD.Idx * pitch;
            }
            if (_cranked)
            {
                // with the crank's leverage the train will turn, but heavily: the wheel comes on at its own
                // pace however fast the hand circles
                if (!_armed)
                {
                    _armed = true;
                    _windFrom = x;
                    _trainD.MaxX = double.PositiveInfinity;
                    _trainD.Damping = 60.0;
                    _trainD.MaxLead = 0.115;
                }
                if (!_liftStarted && x > _windFrom + 0.15)
                    LiftStarted();
                if (!_wound)
                {
                    _progress = Math.Max(_progress, Math.Clamp((x - _windFrom) / (Math.Tau * WindTurns), 0.0, 1.0));
                    if (_progress >= 1.0)
                    {
                        _wound = true;
                        _trainD.Release();
                        _trainD.Locked = true;
                        _held = null;
                        _flags.Add("wound");
                        _hintLevel = 0;
                        Play("solve_clunk", 0.9f);
                        Rig.Shake = 0.0015f;
                        LidRaised();
                    }
                }
            }
            else
            {
                // whole, the train carries the weight of the lid: more than a finger can shift
                _trainD.MaxX = _wholeAt + TrainGive;
                if (x > _wholeAt + TrainGive * 0.8 && _trainClock - _stiffSaid > 9.0)
                {
                    _stiffSaid = _trainClock;
                    Hud.Caption("The whole train stirs, and stops. There is weight on it now: more than a finger can shift.", 8.0);
                }
            }
        }
        _shown = Mathf.Lerp(_shown, _progress, 1.0 - Math.Exp(-6.0 * dt));
        _handPart.Basis = TurnBack(2.0 * _shown);           // modelled at LOW; two radians round to HIGH
        if (_cranked)
            _train['C'].Part.Basis = TurnBack(x + _crankPh);

        double h = Math.Min(dt, 0.02);
        _pawlV += (-900.0 * _pawlA - 16.0 * _pawlV) * h;
        _pawlA = Math.Clamp(_pawlA + _pawlV * h, -0.5, 0.5);
        _pawlPart.Basis = TurnBack(_pawlA);

        // each wheel answers to the one before it as soon as both are on their spindles: that is what brings
        // a wheel's teeth into its neighbours' as it drops in, and nudges the ones after it
        _train['D'].Th = x;
        for (int i = 1; i < TrainOrder.Length; i++)
        {
            var prev = _train[TrainOrder[i - 1]];
            var w = _train[TrainOrder[i]];
            bool linked = prev.Placed && w.Placed;
            double ideal = -prev.Th * prev.Teeth / w.Teeth;
            if (linked && !w.Driven)
            {
                w.Driven = true;
                w.Ph = w.Th - ideal;
                double tooth = Math.Tau / w.Teeth;
                w.Tg = Math.Round(w.Ph / tooth) * tooth;
            }
            if (w.Driven)
            {
                w.Ph = Mathf.MoveToward(w.Ph, w.Tg, 1.6 * dt);
                w.Th = ideal + w.Ph;
            }
            if (w.Placed && !(w == _handWheel))
                w.Part.Basis = TurnBack(w.Th);
        }
    }

    // -------------------------------------------------------------------------------------- for testing
    public string DebugTrain() =>
        $"x={_trainD.X:0.000} tooth={_trainD.Idx} min={_trainD.MinX:0.000} max={_trainD.MaxX:0.000} hand={_inHand} fly={_fly} " +
        string.Join(" ", TrainOrder.Select(c => $"{c}:{(_train[c].Placed ? _train[c].Th.ToString("0.000") : "-")}")) +
        $" whole={_trainWhole} cranked={_cranked} progress={_progress:0.000}";

    /// <summary>Offers the wheel in the hand to spindle "A" or "B".</summary>
    public void DebugOffer(string at)
    {
        if (_handWheel != null && !_handLive)
        {
            _handPos = _train[at[0]].Centre + BackOut * HoldOut;
            _handLive = true;
        }
        Offer(_train[at[0]]);
    }

    /// <summary>The middle of a wheel's spindle, on screen.</summary>
    public Vector2 DebugSpindle(string at) => Rig.UnprojectPosition(_train[at[0]].Centre);

    /// <summary>Fits both wheels and the crank, and winds the train to this share of the way.</summary>
    public void DebugWind(double share)
    {
        foreach (char id in "ABC")
            _train[id].Placed = _train[id].Part.Visible = true;
        if (!_cranked)
            CrankSeated(_trainD.X);
        StepTrain();
        _trainD.Put(_windFrom + Math.Tau * WindTurns * share);
    }

    /// <summary>Opens the back without playing the maze.</summary>
    public void DebugOpenBack()
    {
        _maze.Dropped = true;
        _flags.Add("maze");
        _flags.Add("backOpen");
        _ballPart.Visible = false;
        foreach (var m in _backDoors)
            m.Unlock();
    }
}
