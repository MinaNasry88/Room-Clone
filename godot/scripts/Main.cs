using System.Collections.Generic;
using System.Linq;
using Godot;

/// <summary>
/// Vesper, the Godot build: the game itself. Owns the stage, the camera, the pointer, the inventory, the
/// Vesper Glass and the puzzles. The mouse alone is enough; the keys are shortcuts.
///
///   click a side of the casket   lean in to it          scroll out / the arrow / Esc   step back
///   drag the bare table          walk round the casket  scroll in                      lean in closer
///   drag a mechanism             work it                click a thing                  take it, or read it
/// </summary>
public partial class Main : Node3D
{
    private const float ClickSlop = 6f;
    private const float LensR = 0.2f;       // the glass's radius, as a fraction of the screen's height
    private static readonly string[] Sounds =
        { "dial_click", "ring_click", "solve_clunk", "catch_latch", "drawer_thunk", "pickup", "whoosh", "leaf_tick",
          "ball_hit", "ball_roll", "ratchet", "wheel_seat", "lift_rumble", "lift_whirr", "finale_swell", "star_chime" };
    private static readonly Dictionary<string, string> Outer = new()
    {
        ["close"] = "front", ["drawer"] = "front", ["lock"] = "right", ["leftdrawer"] = "left", ["maze"] = "top", ["train"] = "back", ["lift"] = "back",
    };

    /// <summary>A place a click does something: a thing to take, a keyhole.</summary>
    private class Spot
    {
        public string[] Views;
        public System.Func<bool> On;
        public System.Func<Aabb> Box;
        public System.Action Do;
        public bool First;                  // comes before any mechanism under the pointer
        public Node3D Cover;                // the spot cannot be reached through this: a drawer's front
    }

    public Stage Stage { get; private set; }
    public Rig Rig { get; private set; }
    public Hud Hud { get; private set; }

    private readonly HashSet<string> _flags = new();
    private readonly List<Mech> _mechs = new();
    private readonly List<IGrip> _grips = new();     // everything the pointer can take hold of
    private readonly List<Spot> _spots = new();
    private readonly List<System.Action> _frame = new();   // parts that follow a mechanism, each frame
    private readonly List<System.Action> _steps = new();   // physics that is not a single mechanism, each step

    private Mech _star, _ring, _drawer;
    private OmniLight3D _lamp;
    private Node3D _medallion, _orrery;
    private Vector3 _orreryUp;              // where the orrery stands once it has risen

    private double _acc;
    private IGrip _held;
    private bool _pressed, _dragged;
    private Vector2 _pressAt;
    private Vector2 _pointer = new(800, 450);        // where the pointer was last seen
    private readonly Dictionary<string, AudioStream> _snd = new();
    private string _hintKey = "";
    private int _hintLevel;

    private bool _lensOn;
    private float _lensR;
    private Vector2 _lensAt = new(0.5f, 0.5f);
    private ColorRect _lensRect;
    private readonly List<ShaderMaterial> _hidden = new();   // the writing only the glass shows

    private readonly Aabb _casketBox = new(new Vector3(-0.2134f, 0f, -0.2134f), new Vector3(0.4268f, 0.38f, 0.4268f));
    private readonly Aabb _letterBox = new(new Vector3(0.238f, 0f, 0.0685f), new Vector3(0.244f, 0.012f, 0.203f));

    public override async void _Ready()
    {
        Stage = new Stage { Name = "Stage" };
        AddChild(Stage);
        Stage.Build();

        Rig = new Rig { Name = "Rig", Near = 0.02f, Far = 40f };
        AddChild(Rig);
        BuildViews();
        Rig.MakeCurrent();
        // a faint lamp carried with the eye, so whichever side the player leans in to can be read
        Rig.AddChild(_lamp = new OmniLight3D
        {
            LightColor = new Color(1.0f, 0.9f, 0.78f),
            LightEnergy = 0.6f,
            OmniRange = 3f,
            OmniAttenuation = 1f,
            LightSpecular = 0.3f,
            ShadowEnabled = false,
            LightCullMask = Stage.LayerCasket | Stage.LayerGloss,
        });

        Hud = new Hud();
        AddChild(Hud);
        Hud.BackPressed += StepBack;
        Hud.HintPressed += Hint;
        Hud.SlotPressed += OnSlot;

        foreach (string s in Sounds)
            _snd[s] = GD.Load<AudioStream>($"res://assets/audio/{s}.wav");

        BuildItems();
        BuildInspect();
        BuildLens();
        BuildLetterLayer();
        BuildFront();
        BuildCupboard();
        BuildSigns();
        BuildLid();
        BuildTrain();
        BuildOrrery();
        BuildLift();

        if (OS.GetCmdlineUserArgs().Contains("--glass"))
            GiveGlass();
        if (OS.GetCmdlineUserArgs().Contains("--play"))
            DebugPlay();
        await ToSignal(GetTree().CreateTimer(1.2), SceneTreeTimer.SignalName.Timeout);
        Hud.Caption("A casket on a table, and a letter beside it.");
    }

    // -------------------------------------------------------------------------------------------- views
    private void BuildViews()
    {
        var cams = Stage.Data.GetProperty("cameras");
        var hero = cams.GetProperty("Cam_Hero");
        var top = cams.GetProperty("Cam_Top");
        // the Blender hero camera, a little wider and aimed lower so the letter is in the picture
        Rig.SetHero(Stage.B2G(hero.GetProperty("loc")), Stage.B2G(0.07, -0.04, 0.125), 42f);
        Rig.AddView("front", Stage.B2G(0.06, -1.08, 0.34), Stage.B2G(0.0, -0.19, 0.185), 50f);
        Rig.AddView("close", Stage.B2G(0.03, -0.68, 0.265), Stage.B2G(0.0, -0.19, 0.232), 50f);
        Rig.AddView("drawer", Stage.B2G(0.05, -0.66, 0.44), Stage.B2G(0.0, -0.25, 0.10), 50f);
        Rig.AddView("lock", Stage.B2G(0.84, -0.04, 0.29), Stage.B2G(0.19, 0.0, 0.228), 50f);
        Rig.AddView("leftdrawer", Stage.B2G(-0.62, -0.05, 0.52), Stage.B2G(-0.25, 0.0, 0.10), 50f);
        Rig.AddView("right", Stage.B2G(1.08, -0.06, 0.34), Stage.B2G(0.19, 0.0, 0.185), 50f);
        // from above the candle, which stands before this side
        Rig.AddView("left", Stage.B2G(-0.98, 0.0, 0.66), Stage.B2G(-0.19, 0.0, 0.19), 50f);
        Rig.AddView("back", Stage.B2G(-0.06, 1.08, 0.34), Stage.B2G(0.0, 0.19, 0.185), 50f);
        Rig.AddView("top", Stage.B2G(top.GetProperty("loc")), Stage.B2G(top.GetProperty("target")), (float)Stage.Num(top, "lens", 50.0));
        var letter = Stage.Data.GetProperty("letter");
        double a = Stage.Num(letter, "rot_z", 0.0);
        var at = Stage.B2G(letter.GetProperty("origin"));
        Rig.AddView("letter", at + new Vector3(0f, 0.5f, 0f), at, 50f, Stage.B2G(-Mathf.Sin(a), Mathf.Cos(a), 0.0));
    }

    public void Go(string view, float dur = 1.4f)
    {
        if (Rig.View == view || _inspectId != null || _clock < _viewLock)
            return;                 // (the finale holds the view on the sun while it opens)
        Rig.Go(view, dur);
        Hud.SetBack(view != Rig.Hero);
        Play("whoosh", 0.25f);
    }

    /// <summary>Scroll out, the arrow, or Esc.</summary>
    public void StepBack()
    {
        if (_starTaken)
            return;
        if (_inspectId != null)
        {
            CloseInspect();
            return;
        }
        if (Rig.View == Rig.Hero)
            return;
        if (Outer.TryGetValue(Rig.View, out string outer))
        {
            Go(outer, 1.2f);
            return;
        }
        Rig.StandBefore(Rig.View is "letter" or "top" ? "front" : Rig.View);
        Go(Rig.Hero);
    }

    /// <summary>Scroll in.</summary>
    public void LeanIn()
    {
        if (_inspectId != null)
            return;
        if (Rig.View == Rig.Hero)
            Go(Rig.Facing());
        else if (Rig.View == "front")
            Go(_flags.Contains("hours") && !_flags.Contains("medallion") ? "drawer" : "close", 1.2f);
        else if (Rig.View == "right")
            Go("lock", 1.2f);
        else if (Rig.View == "left" && _flags.Contains("dials"))
            Go("leftdrawer", 1.2f);
        else if (Rig.View == "back" && _flags.Contains("backOpen"))
            Go("train", 1.2f);
        else if (Rig.View == "top" && !_maze.Dropped)
            Go("maze", 1.2f);
    }

    // ------------------------------------------------------------------------------------------ pointer
    private string Mode => _inspectId != null ? "inspect" : Rig.View;

    private (Vector3 o, Vector3 d) Ray(Vector2 at)
    {
        Camera3D cam = _inspectId != null ? _inspectCam : Rig;
        return (cam.ProjectRayOrigin(at), cam.ProjectRayNormal(at));
    }

    private IGrip GripUnder(Vector2 at)
    {
        // a thing to take comes before the drawer it lies in; and the crank stays in the hand while the
        // view draws back from it
        if (_inspectId == null && ((Rig.Moving && Rig.View != "lift") || SpotUnder(at, true) != null))
            return null;
        var (o, d) = Ray(at);
        string mode = Mode;
        return _grips.FirstOrDefault(g => g.Views.Contains(mode) && g.Pick(o, d));
    }

    private Spot SpotUnder(Vector2 at, bool first)
    {
        if (Rig.Moving || _inspectId != null)
            return null;
        var (o, d) = Ray(at);
        return _spots.FirstOrDefault(s =>
        {
            if (s.First != first || !s.Views.Contains(Rig.View) || !s.On() || Interact.RayBox(s.Box(), o, d) is not Vector3 hit)
                return false;
            return s.Cover == null || Interact.RayBox(Interact.Bounds(s.Cover), o, d) is not Vector3 c
                || o.DistanceSquaredTo(c) > o.DistanceSquaredTo(hit);
        });
    }

    /// <summary>What a click here would do: "" for nothing.</summary>
    private string ClickTarget(Vector2 at)
    {
        if (_inspectId != null)
            return OnHeld(at) ? "" : "away";
        if (Rig.Moving)
            return "";
        if (Rig.View == "letter")
            return "fold";
        if (SpotUnder(at, true) != null || SpotUnder(at, false) != null)
            return "spot";
        var (o, d) = Ray(at);
        var hitBox = Interact.RayBox(_casketBox, o, d);
        var hitLetter = Interact.RayBox(_letterBox, o, d);
        if (hitLetter is Vector3 l && (hitBox is not Vector3 hb || o.DistanceTo(l) < o.DistanceTo(hb)))
            return "letter";
        if (hitBox is Vector3 p && Rig.View == Rig.Hero)
        {
            var e = _casketBox.End;
            if (Mathf.Abs(p.Y - e.Y) < 1e-4f)
                return "top";
            if (Mathf.Abs(p.Z - e.Z) < 1e-4f)
                return "front";
            if (Mathf.Abs(p.X - e.X) < 1e-4f)
                return "right";
            if (Mathf.Abs(p.X - _casketBox.Position.X) < 1e-4f)
                return "left";
            return "back";
        }
        return "";
    }

    private void Click(Vector2 at)
    {
        string t = ClickTarget(at);
        switch (t)
        {
            case "":
                break;
            case "fold":
                StepBack();
                break;
            case "away":
                CloseInspect();
                break;
            case "spot":
                (SpotUnder(at, true) ?? SpotUnder(at, false)).Do();
                break;
            case "letter":
                Go("letter");
                _flags.Add("read");
                break;
            default:
                Go(t);
                break;
        }
    }

    public override void _Input(InputEvent e)
    {
        if (_playing && e.Device != PlayDevice)
            return;
        if (e is InputEventMouse m)
            _pointer = m.Position;
    }

    public override void _UnhandledInput(InputEvent e)
    {
        if (_playing && e.Device != PlayDevice)
            return;                 // the scripted player is at work: a real pointer is left out of it
        switch (e)
        {
            case InputEventMouseButton { ButtonIndex: MouseButton.Left } b:
                if (b.Pressed)
                {
                    _held = GripUnder(b.Position);
                    if (_held != null)
                    {
                        var (o, d) = Ray(b.Position);
                        _held.Grab(o, d);
                    }
                    else
                    {
                        _pressed = true;
                        _dragged = false;
                        _pressAt = b.Position;
                    }
                }
                else
                {
                    if (_held != null)
                    {
                        _held.Release();
                        _held = null;
                    }
                    else if (_pressed && !_dragged)
                    {
                        Click(b.Position);
                    }
                    _pressed = false;
                }
                break;
            case InputEventMouseButton { Pressed: true, ButtonIndex: MouseButton.WheelDown }:
                if (!Rig.Moving || _inspectId != null)
                    StepBack();
                break;
            case InputEventMouseButton { Pressed: true, ButtonIndex: MouseButton.WheelUp }:
                if (!Rig.Moving)
                    LeanIn();
                break;
            case InputEventMouseMotion mm:
                if (_held != null)
                {
                    var (o, d) = Ray(mm.Position);
                    _held.Drag(o, d);
                }
                else if (_pressed)
                {
                    if (mm.Position.DistanceTo(_pressAt) > ClickSlop)
                        _dragged = true;
                    if (_dragged && _inspectId != null)
                    {
                        SpinHeld(mm.Relative.X * 0.0085f, mm.Relative.Y * 0.0085f);
                        _spin = mm.Relative * 0.25f;
                    }
                    else if (_dragged && Rig.View == Rig.Hero)
                        Rig.Walk(-mm.Relative.X * 0.22f);
                }
                break;
            case InputEventKey { Pressed: true, Echo: false } k:
                switch (k.Keycode)
                {
                    case Key.Escape: StepBack(); break;
                    case Key.L: ToggleLens(); break;
                    case Key.H: Hint(); break;
                    case Key.Key1: Go(Rig.Hero); break;
                    case Key.Key2: Go("front"); break;
                    case Key.Key3: Go("top"); break;
                    case Key.Key4: Go("close"); break;
                    case Key.Key5: Go("drawer"); break;
                    case Key.Key6: Go("right"); break;
                    case Key.Key7: Go("letter"); break;
                    case Key.Key8: Go("left"); break;
                    case Key.Key0: Go("back"); break;
                    case Key.O: OrreryView(); break;
                }
                break;
        }
    }

    public override void _Process(double delta)
    {
        _acc += Mathf.Clamp(delta, 0.0, 0.05);
        while (_acc >= Mech.Step)
        {
            foreach (var m in _mechs)
                m.Advance(Mech.Step);
            foreach (var st in _steps)
                st();
            _acc -= Mech.Step;
        }
        foreach (var g in _grips)
            g.Apply();
        foreach (var f in _frame)
            f();
        UpdateInspect((float)delta);
        UpdateLens((float)delta);
        UpdateCursor();
    }

    private void UpdateCursor()
    {
        if (Hud.OverUi())
            return;
        var shape = Input.CursorShape.Arrow;
        if (_held != null)
            shape = Input.CursorShape.Drag;
        else if (GripUnder(_pointer) != null || ClickTarget(_pointer) is not ("" or "fold" or "away"))
            shape = Input.CursorShape.PointingHand;
        Input.SetDefaultCursorShape(shape);
    }

    public void Play(string sound, float volume = 1f, float pitch = 1f)
    {
        if (!_snd.TryGetValue(sound, out var stream) || stream == null)
            return;
        var p = new AudioStreamPlayer
        {
            Stream = stream,
            VolumeDb = Mathf.LinearToDb(Mathf.Clamp(volume, 0.01f, 1.5f)),
            PitchScale = pitch,
        };
        AddChild(p);
        p.Finished += p.QueueFree;
        p.Play();
    }

    private Mech AddMech(Mech m)
    {
        _mechs.Add(m.Ready());
        return m;
    }

    // ---------------------------------------------------------------------------------- 1. the hours
    // A silvered ring of the twelve hours turns round a star dial whose red jewel is a pointer. Bring the
    // sixth hour beneath the mark at the top and set the jewel upon it, and the drawer under the face lets go.
    private void BuildFront()
    {
        var centre = Stage.B2G(0.0, -0.19, 0.232);
        var outward = new Vector3(0, 0, 1);         // out of the front face
        var views = new[] { "front", "close" };

        var starPart = Interact.MakePart(Stage, centre, Stage.MeshList(
            "Dial_StarDisc", "Dial_Star", "Dial_StarInner", "Dial_Knob", "Dial_Jewel", "Dial_JewelSeat"));
        _star = AddMech(new Mech { X = 5.0 * Mathf.Pi / 4.0, Damping = 13.0, Friction = 0.4, DetentPitch = Mathf.Pi / 4.0, DetentStrength = 150.0 });
        _star.Notched += (_, sp) => Play("dial_click", Mathf.Clamp(0.45f + (float)sp * 0.15f, 0.4f, 1f), 0.82f);
        _grips.Add(new TurnGrip { Part = starPart, Mech = _star, Centre = centre, Axis = outward, Outer = 0.0585f, Views = views });

        var ringPart = Interact.MakePart(Stage, centre, Stage.MeshList("Dial_HoursRing", "Dial_HoursMarks"));
        _ring = AddMech(new Mech { Damping = 15.0, Friction = 0.5, DetentPitch = Mathf.Tau / 12.0, DetentStrength = 110.0 });
        _ring.Notched += (_, sp) => Play("ring_click", Mathf.Clamp(0.4f + (float)sp * 0.2f, 0.35f, 1f));
        _grips.Add(new TurnGrip { Part = ringPart, Mech = _ring, Centre = centre, Axis = outward, Inner = 0.0585f, Outer = 0.0885f, Views = views });

        _star.Settled += _ => CheckHours();
        _ring.Settled += _ => CheckHours();

        var drawerPart = Interact.MakePart(Stage, Stage.B2G(0.0, -0.19, 0.102), Stage.MeshList(
            "Drawer_Front", "Drawer_Knobs", "Nameplate", "NameplateText", "Drawer_Tray", "Drawer_Velvet"));
        var atRest = Interact.Bounds(drawerPart);
        _medallion = Interact.MakePart(drawerPart, Stage.B2G(0.012, -0.127, 0.0949), Stage.MeshList("Med_Body", "Med_Leaf", "Med_Arm"));
        _drawer = AddMech(new Mech { MinX = 0.0, MaxX = 0.104, Damping = 7.0, Friction = 0.5, Restitution = 0.22, Locked = true });
        _drawer.Limit += (sp, _) => Play("drawer_thunk", Mathf.Clamp((float)sp * 2.5f, 0.15f, 1f));
        _drawer.Changed += (x, _) =>
        {
            if (x > 0.05 && _flags.Add("looked"))
                Go("drawer", 1.6f);
        };
        var drawerViews = new[] { "front", "close", "drawer" };
        var grip = new SlideGrip { Part = drawerPart, Mech = _drawer, Axis = outward, Views = drawerViews };
        grip.Setup(atRest);
        _grips.Add(grip);
        _spots.Add(new Spot
        {
            Views = drawerViews, First = true, On = () => _drawer.X > 0.01 && _medallion.Visible,
            Cover = Stage.Meshes.GetValueOrDefault("Drawer_Front"),
            Box = () => Interact.Bounds(_medallion).Grow(0.004f),
            Do = () =>
            {
                if (_drawer.X < 0.045)
                    Hud.Caption("The drawer is barely open.", 4.0);
                else
                    TakeMedallion();
            },
        });
    }

    private void CheckHours()
    {
        if (!_flags.Contains("hours") && _ring.SettledAt(12, 6) && _star.SettledAt(8, 0))
            SolveHours();
    }

    private async void SolveHours()
    {
        _flags.Add("hours");
        _star.Locked = true;
        _ring.Locked = true;
        _held?.Release();
        _held = null;
        Play("solve_clunk", 0.9f);
        Rig.Shake = 0.0012f;
        await ToSignal(GetTree().CreateTimer(0.35), SceneTreeTimer.SignalName.Timeout);
        _drawer.Unlock(0.24);
        Play("catch_latch");
        Hud.Caption("Somewhere beneath the star, a catch lets go.", 7.0);
        _hintLevel = 0;
    }

    public void TakeMedallion()
    {
        Take("medallion", _medallion);
    }

    // ---------------------------------------------------------------------------------- Vesper Glass
    // The glass is a round lens that follows the pointer, as in the browser game. Inside it the scene is
    // magnified and cooled, and writing that is not otherwise there shows through.
    private void BuildLens()
    {
        var layer = new CanvasLayer { Layer = 1 };
        AddChild(layer);
        _lensRect = new ColorRect
        {
            MouseFilter = Control.MouseFilterEnum.Ignore,
            Material = new ShaderMaterial { Shader = GD.Load<Shader>("res://shaders/lens.gdshader") },
            Visible = false,
        };
        layer.AddChild(_lensRect);
        _lensRect.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect);
    }

    private void BuildLetterLayer()
    {
        var letter = Stage.Data.GetProperty("letter");
        var hid = letter.GetProperty("hidden");
        float a = (float)Stage.Num(letter, "rot_z", 0.0);
        var gx = new Vector3(Mathf.Cos(a), 0f, -Mathf.Sin(a));      // along the handwriting
        var gy = new Vector3(-Mathf.Sin(a), 0f, -Mathf.Cos(a));     // up the page
        float side = (float)Stage.Num(hid, "size", 7.0) / 100f;
        var mat = new ShaderMaterial { Shader = GD.Load<Shader>("res://shaders/hidden_ink.gdshader") };
        mat.SetShaderParameter("mask", GD.Load<Texture2D>("res://assets/textures/" + Stage.Str(hid, "texture")));
        var quad = new MeshInstance3D
        {
            Mesh = new QuadMesh { Size = new Vector2(side, side) },
            MaterialOverride = mat,
            CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
        };
        Stage.AddChild(quad);
        var origin = Stage.B2G(letter.GetProperty("origin"));
        var c = hid.GetProperty("centre");
        float cx = (float)c[0].GetDouble() / 100f, cy = (float)c[1].GetDouble() / 100f;
        quad.GlobalTransform = new Transform3D(new Basis(gx, gy, Vector3.Up), origin + gx * cx + gy * cy + Vector3.Up * 0.0026f);
        _hidden.Add(mat);
    }

    public void GiveGlass()
    {
        Take("glass", _nicheGlass);
    }

    public void ToggleLens()
    {
        if (!_flags.Contains("glass") || _inspectId != null || _orreryDone)
            return;                 // once the worlds are home there is nothing left for the glass to show
        _lensOn = !_lensOn;
        Hud.SetActive("glass", _lensOn);
        if (_lensOn)
        {
            _lensAt = _pointer / GetViewport().GetVisibleRect().Size;
            if (_flags.Add("lens_used"))
                Hud.Caption("Through the glass the room goes cold and blue.", 5.0);
        }
    }

    private void UpdateLens(float dt)
    {
        _lensR = Mathf.Lerp(_lensR, _lensOn && _inspectId == null ? LensR : 0f, 1f - Mathf.Exp(-dt * 9f));
        if (_lensR < 0.002f)
            _lensR = 0f;
        var size = GetViewport().GetVisibleRect().Size;
        float aspect = size.X / Mathf.Max(size.Y, 1f);
        if (_lensOn)
            _lensAt = _lensAt.Lerp(_pointer / size, 1f - Mathf.Exp(-dt * 16f));
        _lensRect.Visible = _lensR > 0f;
        foreach (var m in _hidden.Append((ShaderMaterial)_lensRect.Material))
        {
            m.SetShaderParameter("lens", _lensAt);
            m.SetShaderParameter("lens_r", _lensR);
            m.SetShaderParameter("aspect", aspect);
        }
    }

    private void OnSlot(string item)
    {
        if (_starTaken)
            return;
        if (_inspectId != null)
            CloseInspect();
        else if (item == "glass")
            ToggleLens();
        else if (TakeInHand(item) || (AtTrain && _train.Values.Any(w => w.Item == item)))
            return;                     // before the train a wheel is taken in hand, not held up to be looked at
        else
            OpenInspect(item);
    }

    // ------------------------------------------------------------------------------------------- hints
    /// <summary>Tiered: each press on the same puzzle says a little more.</summary>
    public void Hint()
    {
        if (_starTaken)
            return;
        var (key, lines) = HintLines();
        if (key != _hintKey)
        {
            _hintKey = key;
            _hintLevel = 0;
        }
        Hud.Caption(lines[Mathf.Min(_hintLevel, lines.Length - 1)], 8.0);
        _hintLevel++;
    }

    private (string key, string[] lines) HintLines()
    {
        bool has(string f) => _flags.Contains(f);
        if (!has("hours"))
            return ("hours", new[]
            {
                "The letter on the table is worth reading first. Click it.",
                "Two things turn on the front face: the silvered ring of the hours, and the star within it. Click the front of the casket, then drag them round.",
                "Bring the sixth hour beneath the mark, and set the jewel upon it.",
            });
        if (!has("medallion"))
            return ("drawer", new[] { "Something let go beneath the star. Look lower.", "The drawer under the front face is loose. Draw it out and take what lies inside." });
        if (!has("key"))
            return ("key", new[] { "The medallion deserves a closer look. Click it in your inventory.", "Its upper leaf turns against the lower. Drag it a quarter turn, clockwise." });
        if (!has("keyIn"))
            return ("lock", new[]
            {
                "A key wants a lock. Try another side of the casket: step back and click its right-hand side.",
                "A small brass tear hangs over the keyhole. Swing it all the way aside, then click the keyhole.",
            });
        if (!has("door"))
            return ("turn", new[] { "The key stands in the lock. Turn it by hand, a quarter turn clockwise." });
        if (!has("glass"))
            return ("glass", new[] { "The little cupboard stands open. Take what it holds." });
        if (!has("dials"))
            return ("dials", new[]
            {
                "The letter promised more, \"for the glass alone\". Raise the glass and read it again.",
                "Three signs glow under the postscript: a comet, a moon, a ringed world. The left-hand side of the casket has three dials.",
                "Set the dials left to right: comet, crescent moon, ringed world, each under its pointer.",
            });
        if (!has("crank") || !has("gear24"))
            return ("drawerL", new[] { "A drawer on the left-hand side has come loose. Empty it." });
        if (!has("gear12"))
            return ("gear12", new[] { "There was a small wheel hanging in the cupboard on the right-hand side." });
        if (!has("maze"))
            return ("maze", new[]
            {
                "There is a steel ball under the glass in the lid.",
                "Lean over the lid and drag across the glass: the tray tips the way you pull, and the ball rolls downhill.",
                "Work the ball inward, ring by ring, through the gaps, and let it fall through the hole in the middle.",
            });
        if (!has("train"))
            return ("train", new[]
            {
                "Two doors have sprung open on the back. Behind them is a train of wheels, and two spindles stand bare.",
                "Go round to the back and lean in. Click a wheel in your inventory to take it in hand, then click a bare spindle to offer it.",
                "The small wheel belongs on the spindle between the first two wheels; the great wheel on the one further along.",
            });
        if (!has("cranked"))
            return ("crank", new[]
            {
                "The train is whole, and too stiff for a finger. It wants a handle.",
                "Take the crank in hand from your inventory, and click the square boss in the middle of the first wheel.",
            });
        if (!has("wound"))
            return ("wind", new[]
            {
                "Wind the crank: drag it round and round, clockwise.",
                "It is heavy. Keep circling: the lid climbs as the hand above the wheels goes from SHUT to OPEN.",
            });
        if (_starUp)
            return ("star", new[]
            {
                Rig.View == "orrery" ? "The star stands free of the sun. Take it."
                    : "The star has risen out of the sun. Lean in to it: click the open casket, or press O.",
            });
        if (_orreryDone)
            return ("finale", new[] { "Watch the sun." });
        if (Rig.View != "orrery")
            return ("lean", new[] { "Three small worlds have risen under the lid. Lean in to them: click the open casket, or press O." });
        if (_lensOn)
            return ("ghosts", new[]
            {
                "Push each world round until it stands inside its own ghost: the red world over the star, " +
                "the ringed world over the ringed sign, the pale world over the crescent.",
            });
        if (_ghostSaid)
            return ("glassAgain", new[] { "The glass shows where each world stood that winter. Raise it again (press L), and push each world into its ghost." });
        return ("orrery", new[]
        {
            "Each world can be pushed around the sun. The glass shows where each stood that winter: " +
            "raise it (click it, or press L) and look at the orrery through it.",
        });
    }

    // ------------------------------------------------------------------------------------- for testing
    /// <summary>The state of the game in one line, for automated play-tests.</summary>
    public string DebugState() =>
        $"view={Rig.View} moving={Rig.Moving} flags=[{string.Join(",", _flags.OrderBy(f => f))}] " +
        $"ring={_ring.Idx} star={_star.Idx} drawer={_drawer.X:0.###} held={_held != null} lens={_lensOn} " +
        $"inspect={_inspectId} leaf={_leaf?.X:0.##} cover={_cover.X:0.##} key={_keyTurn.X:0.##} door={_door.X:0.##} " +
        $"signs={string.Join("/", _signs.Select(m => ((m.Idx % 8) + 8) % 8))} drawerL={_drawerL.X:0.###}";

    /// <summary>Where a point of the Blender scene is on the screen, for automated play-tests.</summary>
    public Vector2 DebugScreen(float x, float y, float z) => Rig.UnprojectPosition(Stage.B2G(x, y, z));

    /// <summary>Where a named moving part is on the screen, for automated play-tests.</summary>
    public Vector2 DebugPartAt(string what)
    {
        Node3D n = what switch
        {
            "cover" => _coverPart, "key" => _keyPart, "glass" => _nicheGlass, "gear12" => _nicheGear,
            "crank" => _crankPart, "gear24" => _gear24Part, "drawerL" => _drawerLPart, _ => _medallion,
        };
        return Rig.UnprojectPosition(Interact.Bounds(n).GetCenter());
    }

    /// <summary>Opens the cupboard without the medallion and key, for automated play-tests.</summary>
    public void DebugOpenCupboard()
    {
        _flags.UnionWith(new[] { "hours", "medallion", "key", "keyIn" });
        _cover.Put(2.05);
        OpenCupboard();
    }

    /// <summary>Sets the three dials, for automated play-tests.</summary>
    public void DebugSolveSigns()
    {
        for (int i = 0; i < 3; i++)
            _signs[i].Put(_signCode[i] * System.Math.PI / 4.0);
        SolveSigns();
    }

    /// <summary>Hands the player an item without the puzzle before it, for automated play-tests.</summary>
    public void DebugGive(string id) => Take(id);

    /// <summary>Where the medallion is on the screen, for automated play-tests.</summary>
    public Vector2 DebugMedallionAt() => Rig.UnprojectPosition(Interact.Bounds(_medallion).GetCenter());
}
