using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

/// <summary>
/// The orrery: the ninth puzzle, and the ending. Three worlds ride three arms about a sun shut like a bud,
/// each arm with twelve stations to the turn. The Vesper Glass shows where each world stood that winter: a
/// ghost of its arm in the air, and its sign marked on the table. When all three rest in their ghosts the
/// sun's six petals tip open, the star climbs out of it, and taking the star ends the game. The numbers and
/// the timings are the Unreal build's (BP_Orrery).
/// </summary>
public partial class Main
{
    private const float PetalOpen = 100f;       // degrees a petal tips outward
    private const float CoreRise = 0.028f;      // how far the star climbs out of the open sun
    private const float StarReach = 0.03f;      // how near the star a click must come to take it
    private const float WorldReach = 0.023f;    // and how near a world a press must come to take hold of it
    // the finale multiplies the sun's glow and the star's own; taking the star multiplies the glow again
    private const float FinaleGlow = 2.2f, FinaleCore = 7f, TakeGlow = 2.5f;
    private const string EndText =
        "The first star of every evening, kept in brass for a winter that never quite ended. It is yours now. " +
        "Keep it from men who count the stars only to own them.";

    private class World
    {
        public Mech Mech;
        public float Orbit;         // the radius it rides at
        public int Want;            // the station it stood at that winter
    }

    /// <summary>
    /// A world on its arm. It is taken hold of where the pointer meets the plane the worlds ride in, by
    /// whichever world stands nearest there (from the low view one world often hangs before another), and
    /// pushed round the sun by the pointer's change of bearing.
    /// </summary>
    private class WorldGrip : IGrip
    {
        public Main Game;
        public int Index;
        public TurnGrip Turn;
        public string[] Views => Turn.Views;
        public bool Pick(Vector3 o, Vector3 d) => Game.WorldUnder(o, d) == Index;
        public void Grab(Vector3 o, Vector3 d) => Turn.Grab(o, d);
        public void Drag(Vector3 o, Vector3 d) => Turn.Drag(o, d);
        public void Release() => Turn.Release();
        public void Apply() => Turn.Apply();
    }

    private readonly List<World> _worlds = new();
    private readonly List<(Node3D Part, Vector3 Axis)> _petals = new();
    private ShaderMaterial _ghostLook, _marks;
    private Node3D _corePart;
    private Vector3 _core0, _sun0;
    private float _plane;                       // the height the worlds ride at, above the orrery's mount
    private Vector3 _orreryCamPos, _orreryCamTgt;
    private float _ghost;                       // how plainly the glass shows what is not there
    private bool _orrerySaid, _ghostSaid, _orreryDone, _starUp, _starTaken, _ended;
    private double _clock, _viewLock, _glassT, _finaleT, _takeT;
    private int _finaleStage, _petalsTicked;
    private float _starSpin, _glowScale = 1f, _coreScale = 1f;
    private Control _endCard;

    // Modelled risen, with each world at the station it starts from. Until the crank lifts the lid the whole
    // of it waits sunk in its well, under the maze (Main.Lift).
    private void BuildOrrery()
    {
        var data = Stage.Data.GetProperty("orrery");
        var names = Stage.Data.GetProperty("objects").EnumerateObject()
            .Where(p => Stage.Str(p.Value, "collection") == "Orrery").Select(p => p.Name).ToArray();
        _orrery = Interact.MakePart(Stage, Stage.B2G(data.GetProperty("mount")), Stage.MeshList(names));
        _orreryUp = _orrery.Position;
        _sunk = (float)Stage.Num(data, "sunk", 0.0);

        int stations = (int)Stage.Num(data, "stations", 12.0);
        double step = Math.Tau / stations;
        _plane = (float)Stage.Num(data, "plane", 0.068);
        var centre = new Vector3(0f, _plane, 0f);       // the sun's middle, from the mount
        var axis = _orrery.GlobalPosition + centre;
        var views = new[] { "orrery" };

        // what is not there: one look for every ghost, lit only inside the glass
        _ghostLook = new ShaderMaterial { Shader = GD.Load<Shader>("res://shaders/ghost.gdshader") };
        _hidden.Add(_ghostLook);

        var start = data.GetProperty("start");
        var target = data.GetProperty("target");
        var orbits = data.GetProperty("orbits");
        for (int i = 0; i < 3; i++)
        {
            var meshes = Stage.Meshes.Where(kv => kv.Key.StartsWith($"Orrery_Arm{i + 1}_")).Select(kv => kv.Value).ToList();
            var part = Interact.MakePart(_orrery, axis, meshes);
            int from = start[i].GetInt32(), want = target[i].GetInt32();

            // its ghost: the arm again, standing where it stood that winter
            var ghost = new Node3D { Name = $"Ghost_Arm{i + 1}" };
            _orrery.AddChild(ghost);
            ghost.Transform = new Transform3D(new Basis(Vector3.Up, (float)((want - from) * step)), part.Position);
            foreach (var m in meshes)
            {
                var copy = (MeshInstance3D)m.Duplicate();
                copy.MaterialOverride = _ghostLook;
                copy.CastShadow = GeometryInstance3D.ShadowCastingSetting.Off;
                ghost.AddChild(copy);
            }

            // seen from above a world goes anticlockwise as x grows: station k stands at x = k * step
            int n = i;
            var mech = AddMech(new Mech { X = from * step, DetentPitch = step, DetentStrength = 90.0, Damping = 10.0, Friction = 0.6 });
            mech.Notched += (_, sp) => Play("dial_click", 0.6f, 0.86f + 0.13f * n);
            _worlds.Add(new World { Mech = mech, Orbit = (float)orbits[i].GetDouble(), Want = want });
            _grips.Add(new WorldGrip
            {
                Game = this, Index = i,
                Turn = new TurnGrip
                {
                    Part = part, Mech = mech, Frame = _orrery, Centre = centre, Axis = Vector3.Up, Up = Vector3.Forward,
                    Sign = -1.0, ModelX = from * step, MinTrack = 0.016f, Views = views,
                },
            });
        }

        // the sun: six petals hinged at the foot of the bud, and the star shut inside them
        float sunR = (float)Stage.Num(data.GetProperty("sun"), "r", 0.0205);
        for (int k = 1; k <= 6; k++)
        {
            if (!Stage.Meshes.TryGetValue($"Orrery_Petal_{k}", out var petal))
                continue;
            var mid = (petal.GlobalTransform * petal.GetAabb()).GetCenter();
            var outward = new Vector3(mid.X - axis.X, 0f, mid.Z - axis.Z).Normalized();
            var part = Interact.MakePart(_orrery, axis - Vector3.Up * sunR, new[] { petal });
            _petals.Add((part, Vector3.Up.Cross(outward)));         // turning about this tips the petal outward
        }
        _corePart = Interact.MakePart(_orrery, axis, Stage.MeshList("Orrery_Core"));
        _core0 = _corePart.Position;

        // the signs on the table, as the glass shows them: the table from above, seen from the front
        var layer = data.GetProperty("glass_layer");
        float side = (float)Stage.Num(layer, "side", 0.236);
        _marks = new ShaderMaterial { Shader = GD.Load<Shader>("res://shaders/hidden_ink.gdshader") };
        _marks.SetShaderParameter("mask", GD.Load<Texture2D>("res://assets/textures/" + Stage.Str(layer, "texture")));
        _marks.SetShaderParameter("color", new Color(0.56f, 0.88f, 1.0f));
        _hidden.Add(_marks);
        var table = Stage.Meshes.GetValueOrDefault("Orrery_Base");
        float top = table != null ? (table.GlobalTransform * table.GetAabb()).End.Y - _orrery.GlobalPosition.Y : 0.006f;
        var quad = new MeshInstance3D
        {
            Mesh = new QuadMesh { Size = new Vector2(side, side) },
            MaterialOverride = _marks,
            CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
        };
        _orrery.AddChild(quad);
        quad.Transform = new Transform3D(new Basis(Vector3.Right, Vector3.Forward, Vector3.Up), new Vector3(0f, top + 0.0006f, 0f));

        // under the raised lid, leaning over the table; the finale draws in from here to the sun
        _orreryCamPos = Stage.B2G(0.05, -0.46, 0.62);
        _orreryCamTgt = Stage.B2G(0.0, 0.01, 0.38);
        Rig.AddView("orrery", _orreryCamPos, _orreryCamTgt, 45f);

        _spots.Add(new Spot
        {
            Views = views, First = true, On = () => _starUp && !_starTaken,
            Box = () =>
            {
                var c = _corePart.GlobalPosition;
                return new Aabb(c - Vector3.One * StarReach, Vector3.One * (2f * StarReach));
            },
            Do = TakeStar,
        });

        _orrery.Position = _orreryUp - new Vector3(0f, _sunk, 0f);
        BuildEndCard();
        _frame.Add(StepOrrery);
    }

    /// <summary>The world the pointer's ray would take hold of, or -1.</summary>
    private int WorldUnder(Vector3 o, Vector3 d)
    {
        if (!_lidUp || _orreryDone || _inspectId != null)
            return -1;
        var inv = _orrery.GlobalTransform.AffineInverse();
        o = inv * o;
        d = inv.Basis * d;
        if (Mathf.Abs(d.Y) < 1e-4f || (_plane - o.Y) / d.Y <= 0f)
            return -1;
        var p = o + d * ((_plane - o.Y) / d.Y);
        int best = -1;
        float reach = WorldReach;
        for (int i = 0; i < _worlds.Count; i++)
        {
            float a = (float)_worlds[i].Mech.X, r = _worlds[i].Orbit;
            float gap = p.DistanceTo(new Vector3(r * Mathf.Sin(a), _plane, r * Mathf.Cos(a)));
            if (gap < reach)
            {
                reach = gap;
                best = i;
            }
        }
        return best;
    }

    /// <summary>Lean in over the orrery: a click on the open casket, or O.</summary>
    private void OrreryView()
    {
        if (!_lidUp || _starTaken)
            return;
        Go("orrery", 1.6f);
        if (!_orrerySaid && Rig.View == "orrery")
        {
            _orrerySaid = true;
            Hud.Caption("Three worlds on three arms. Each can be pushed around the sun.", 8.0);
        }
    }

    private void StepOrrery()
    {
        float dt = Mathf.Clamp((float)GetProcessDeltaTime(), 0f, 0.05f);
        _clock += dt;
        bool up = _lidUp && !_orreryDone;
        bool live = up && Rig.View == "orrery" && _inspectId == null;

        // the ghosts come up slowly once the lid is raised, and go when the worlds are home
        _ghost = Mathf.MoveToward(_ghost, up ? 1f : 0f, 0.8f * dt);
        _ghostLook.SetShaderParameter("gain", _ghost);
        _marks.SetShaderParameter("gain", 2.0f * _ghost);
        _marks.SetShaderParameter("shade", 0.6f * _ghost);
        if (live && _lensOn && !_ghostSaid)
        {
            _glassT += dt;
            if (_glassT > 1.0)
            {
                _ghostSaid = true;
                _hintLevel = 0;
                Hud.Caption("Through the glass three ghosts hang in the air: each world, where it stood that winter.", 9.0);
            }
        }

        if (up && _worlds.All(w => w.Mech.SettledAt(12, w.Want)))
            SolveOrrery();
        Finale(dt);
        Star(dt);
    }

    private void SolveOrrery()
    {
        if (_lensOn)
            ToggleLens();
        _orreryDone = true;
        foreach (var w in _worlds)
        {
            w.Mech.Release();
            w.Mech.Locked = true;
        }
        _held = null;
        _flags.Add("orrery");
        _hintLevel = 0;
        _finaleT = 0.0;
        _finaleStage = 1;
    }

    /// <summary>One clock runs it: the clunk, the swell, the petals, the star, the camera drawing in.</summary>
    private void Finale(float dt)
    {
        if (_finaleStage == 0)
            return;
        _finaleT += dt;
        float t = (float)_finaleT;
        if (_finaleStage == 1 && t >= 0.25f)
        {
            _finaleStage = 2;
            Play("solve_clunk", 0.9f);
            Rig.Shake = 0.002f;
            if (_inspectId != null)
                CloseInspect();
            if (Rig.View != "orrery")
            {
                Rig.Go("orrery", 1.2f);
                Hud.SetBack(true);
            }
            _viewLock = _clock + 5.0;
            Hud.Caption("Each world stands where it stood that winter. The sun begins to open.", 5.0);
        }
        if (_finaleStage == 2 && t >= 0.95f)
        {
            _finaleStage = 3;
            Play("finale_swell", 0.9f);
        }
        if (!_starTaken)
        {
            _glowScale = Mathf.Lerp(1f, FinaleGlow, EaseInOut((t - 0.95f) / 4.5f));
            _coreScale = Mathf.Lerp(1f, FinaleCore, EaseInOut((t - 2.2f) / 3.0f));
        }

        // the petals go one after another, each overshooting a little before it settles open
        if (_petalsTicked < _petals.Count && t >= 1.0f + 0.2f * _petalsTicked)
        {
            _petalsTicked++;
            Play("leaf_tick", 0.7f, 0.9f + 0.05f * _petalsTicked);
        }
        for (int k = 0; k < _petals.Count; k++)
        {
            float u = Mathf.Clamp((t - (1.0f + 0.2f * k)) / 1.9f, 0f, 1f) - 1f;
            float open = 1f + 2.70158f * u * u * u + 1.70158f * u * u;
            _petals[k].Part.Basis = new Basis(_petals[k].Axis, Mathf.DegToRad(PetalOpen * open));
        }

        // the star climbs out, turning; its light climbs with it
        float rise = CoreRise * EaseInOut((t - 2.2f) / 2.2f);
        _starSpin += dt * 24f * Mathf.Clamp((t - 2.2f) / 2.2f, 0f, 1f);
        float swell = 1f + 3f * Mathf.Pow(Mathf.Clamp((float)(_takeT / 1.6), 0f, 1f), 2f);
        _corePart.Transform = new Transform3D(
            new Basis(Vector3.Up, Mathf.DegToRad(_starSpin)).Scaled(Vector3.One * swell), _core0 + Vector3.Up * rise);
        if (_sun != null)
        {
            if (_sun0 == Vector3.Zero)
                _sun0 = _sun.Position;
            _sun.Position = _sun0 + Vector3.Up * rise;
        }

        float draw = EaseInOut((t - 0.6f) / 4.6f);
        Rig.AddView("orrery", _orreryCamPos.Lerp(Stage.B2G(0.04, -0.35, 0.53), draw),
            _orreryCamTgt.Lerp(Stage.B2G(0.0, 0.0, 0.41), draw), 45f);

        if (_finaleStage == 3 && t >= 4.5f)
        {
            _finaleStage = 4;
            _starUp = true;
            _hintLevel = 0;
            Hud.Caption("There it is. The first star of every evening, kept in brass.", 9.0);
        }
    }

    private void TakeStar()
    {
        if (!_starUp || _starTaken)
            return;
        _starTaken = true;
        _takeT = 0.0;
        _viewLock = double.PositiveInfinity;
        Play("star_chime", 0.9f);
        Hud.Caption("", 0.01);
    }

    /// <summary>The star in the hand: it swells to white, and the closing card comes up over it.</summary>
    private void Star(float dt)
    {
        if (!_starTaken)
            return;
        _takeT += dt;
        float u = Mathf.Pow(Mathf.Clamp((float)(_takeT / 1.6), 0f, 1f), 2f);
        _glowScale = FinaleGlow * (1f + TakeGlow * u);
        if (_takeT > 1.3)
        {
            _endCard.Visible = true;
            float a = Mathf.Clamp((float)((_takeT - 1.3) / 2.4), 0f, 1f);
            _endCard.Modulate = new Color(1f, 1f, 1f, a);
            if (a >= 1f)
                _ended = true;
        }
    }

    // ----------------------------------------------------------------------------------- the end card
    private void BuildEndCard()
    {
        var layer = new CanvasLayer { Layer = 50 };
        AddChild(layer);
        var back = new ColorRect { Color = new Color(0.012f, 0.011f, 0.016f, 0.8f), Visible = false };
        layer.AddChild(back);
        back.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect);
        back.GuiInput += e =>
        {
            // a click on the card winds the casket back to the beginning
            if (_ended && e is InputEventMouseButton { Pressed: true, ButtonIndex: MouseButton.Left })
                GetTree().ReloadCurrentScene();
        };
        _endCard = back;

        var middle = new CenterContainer { MouseFilter = Control.MouseFilterEnum.Ignore };
        back.AddChild(middle);
        middle.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect);
        var column = new VBoxContainer { MouseFilter = Control.MouseFilterEnum.Ignore };
        column.AddThemeConstantOverride("separation", 0);
        middle.AddChild(column);

        var faces = new[] { "Georgia", "Palatino Linotype", "Times New Roman", "serif" };
        Font face(bool italic, int weight, int spacing) => new FontVariation
        {
            BaseFont = new SystemFont { FontNames = faces, FontItalic = italic, FontWeight = weight },
            SpacingGlyph = spacing,
        };
        void line(string text, Font font, int size, Color colour, float above, float width = 0f)
        {
            if (above > 0f)
                column.AddChild(new Control { CustomMinimumSize = new Vector2(0f, above), MouseFilter = Control.MouseFilterEnum.Ignore });
            var label = new Label
            {
                Text = text, HorizontalAlignment = HorizontalAlignment.Center, MouseFilter = Control.MouseFilterEnum.Ignore,
                AutowrapMode = width > 0f ? TextServer.AutowrapMode.WordSmart : TextServer.AutowrapMode.Off,
                CustomMinimumSize = new Vector2(width, 0f),
            };
            label.AddThemeFontOverride("font", font);
            label.AddThemeFontSizeOverride("font_size", size);
            label.AddThemeColorOverride("font_color", colour);
            label.AddThemeConstantOverride("line_spacing", 8);
            column.AddChild(label);
        }
        line("VESPER", face(false, 300, 28), 46, new Color(0.92f, 0.84f, 0.66f), 0f);
        line(EndText, face(true, 400, 1), 20, new Color(0.86f, 0.80f, 0.68f), 34f, 760f);
        line("END OF THE FIRST CASKET", face(false, 400, 5), 13, new Color(0.62f, 0.55f, 0.40f), 52f);
        line("click to wind it back", face(true, 400, 2), 13, new Color(0.50f, 0.47f, 0.40f), 42f);
    }

    // -------------------------------------------------------------------------------------- for testing
    public string DebugOrrery() =>
        string.Join(" ", _worlds.Select(w => $"{w.Mech.X / (Math.Tau / 12.0):0.00}>{w.Want}")) +
        $" ghost={_ghost:0.00} done={_orreryDone} t={_finaleT:0.00} stage={_finaleStage} starUp={_starUp} taken={_starTaken} ended={_ended} view={Rig.View}";

    /// <summary>Puts the worlds at their stations, all but the last <paramref name="leave"/> of them.</summary>
    public void DebugWorlds(int leave)
    {
        foreach (var w in _worlds.Take(_worlds.Count - leave))
            w.Mech.Put(w.Want * Math.Tau / 12.0);
    }

    /// <summary>Where a world is on screen: 0, 1 or 2.</summary>
    public Vector2 DebugWorld(int i)
    {
        float a = (float)_worlds[i].Mech.X, r = _worlds[i].Orbit;
        return Rig.UnprojectPosition(_orrery.GlobalPosition + new Vector3(r * Mathf.Sin(a), _plane, r * Mathf.Cos(a)));
    }

    /// <summary>Where the star is on screen.</summary>
    public Vector2 DebugStar() => Rig.UnprojectPosition(_corePart.GlobalPosition);

    public void DebugTakeStar() => TakeStar();

    /// <summary>Marks earlier puzzles as done, by their flags: "hours,medallion,...".</summary>
    public void DebugFlags(string names)
    {
        foreach (string f in names.Split(','))
            _flags.Add(f.Trim());
    }
}
