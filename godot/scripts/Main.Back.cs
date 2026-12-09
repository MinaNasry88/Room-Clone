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
    private static readonly string[] TrainViews = { "back", "train" };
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
        _grips.Add(new GatedGrip
        {
            Inner = new TurnGrip { Part = _train['D'].Part, Mech = _trainD, Centre = _train['D'].Centre, Axis = BackOut, Outer = 0.033f, Views = TrainViews },
            On = () => AtTrain && _inHand == null && _fly == 0,
        });

        var pawlAt = Stage.B2G(Stage.Data.GetProperty("back").GetProperty("pawl"));
        _pawlPart = Interact.MakePart(Stage, pawlAt + BackOut * 0.0027f,
            Stage.Meshes.Where(kv => kv.Key.StartsWith("Train_Pawl_")).Select(kv => kv.Value).ToList());

        Rig.AddView("train", Stage.B2G(-0.03, 0.80, 0.30), Stage.B2G(0.0, 0.19, 0.228), 50f);

        // a bare spindle: a click says what is missing, or offers it the wheel in the hand
        foreach (char id in "AB")
        {
            var w = _train[id];
            _spots.Add(new Spot
            {
                Views = TrainViews, First = true,
                On = () => AtTrain && !w.Placed && _fly == 0,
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

    private Wheel SpindleUnder()
    {
        if (PointerOnTrain(0f) is not Vector3 p)
            return null;
        return _train.Values.FirstOrDefault(w => w.Item != null && !w.Placed && p.DistanceTo(w.Centre) < w.Reach);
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
        if (_fly != 0 || _handWheel == null || at.Placed)
            return;
        _flyTo = at;
        _flyT = 0f;
        _flyStage = 0;
        _flyTurn = 0f;
        _flySpin0 = _handSpin;
        _flyDep0 = (_handPos - at.Centre).Dot(BackOut);
        _flyFlat = _handPos - BackOut * _flyDep0;
        _fly = at.Item == _inHand ? 1 : _handWheel.Teeth < at.Teeth ? 2 : 3;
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
        float ang = _flySpin0 + u * 2f;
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
        WheelSeated(w);
    }

    private async void WheelSeated(Wheel w)
    {
        _flags.Add(w.Id == 'A' ? "placed12" : "placed24");
        _hintLevel = 0;
        if (_train['A'].Placed && _train['B'].Placed)
        {
            await Wait(0.9);
            _flags.Add("train");
            Hud.Caption("The train is whole. It wants only a hand to drive it.", 8.0);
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
            // whole, the train carries the weight of the lid: more than a finger can shift
            _trainD.MaxX = _wholeAt + TrainGive;
            if (x > _wholeAt + TrainGive * 0.8 && _trainClock - _stiffSaid > 9.0)
            {
                _stiffSaid = _trainClock;
                Hud.Caption("The whole train stirs, and stops. There is weight on it now: more than a finger can shift.", 8.0);
            }
        }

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
        $" whole={_trainWhole}";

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
