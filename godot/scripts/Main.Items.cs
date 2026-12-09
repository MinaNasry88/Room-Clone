using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

/// <summary>
/// The things the player carries. Each has a model copied from the scene's own meshes; the inventory
/// pictures are rendered from those models, as the browser game renders its own, and a click on a slot
/// holds the thing up to be turned over and examined. The medallion is a puzzle in the hand: its upper
/// leaf turns, and a key unfolds from between the leaves.
/// </summary>
public partial class Main
{
    private record ItemDef(string Name, string Desc, string Taken, float Size, Vector3 Pose, Vector3 Centre);

    private static readonly Dictionary<string, ItemDef> Items = new()
    {
        ["medallion"] = new("Brass medallion", "Two leaves of brass pinned at the heart. The upper one is not quite still.",
            "A medallion: two brass leaves, pinned at the heart.", 0.05f, new Vector3(-0.4f, -0.5f, 0f), Vector3.Zero),
        ["key"] = new("Folding key", "It was a key all along, folded between the leaves.",
            "", 0.08f, new Vector3(-0.6f, -0.5f, 0.5f), new Vector3(0f, -0.016f, 0f)),
        ["glass"] = new("The Vesper Glass", "An eyepiece, cut from something that is not quite glass. It shows what was written in starlight.",
            "The Vesper Glass. Click it in your inventory, or press L, to look through it.", 0.064f,
            new Vector3(0.3f, -0.85f, 0.1f), Vector3.Zero),
        ["gear12"] = new("Small wheel", "Twelve teeth, cut by hand. The bore is worn to fit one spindle and no other.",
            "A small brass wheel. Twelve teeth.", 0.062f, new Vector3(-0.3f, -0.5f, 0f), Vector3.Zero),
        ["gear24"] = new("Great wheel", "Twenty-four teeth in red bronze. Heavy for its size.",
            "A great wheel of red bronze, heavy for its size.", 0.1f, new Vector3(-0.3f, -0.5f, 0f), Vector3.Zero),
        ["crank"] = new("Winding crank", "The square socket is worn bright with use. Someone wound this often.",
            "A winding crank, its socket worn bright.", 0.075f, new Vector3(-0.4f, -0.7f, 0.3f), new Vector3(0f, 0.022f, 0.012f)),
    };

    private readonly Dictionary<string, Node3D> _models = new();       // one of each, kept off stage and copied
    private readonly Dictionary<string, Texture2D> _thumbs = new();

    private SubViewport _inspectVp;
    private Camera3D _inspectCam;
    private ColorRect _veil;
    private TextureRect _inspectPic;
    private Node3D _holder;
    private string _inspectId;
    private Vector2 _spin;
    private Mech _leaf;
    private TurnGrip _leafGrip;

    private bool HasKey => _flags.Contains("key") && !_flags.Contains("keyIn");
    private bool HasMedallion => _flags.Contains("medallion") && !_flags.Contains("key");

    // ------------------------------------------------------------------------------------------- models
    /// <summary>Brings scene space into an item's own: x to its right, y up it, z out of its face.</summary>
    private static Transform3D Into(Vector3 origin, Vector3 up, Vector3 normal)
    {
        up = up.Normalized();
        normal = normal.Normalized();
        return new Transform3D(new Basis(up.Cross(normal), up, normal), origin).AffineInverse();
    }

    private void CopyInto(Node3D parent, Transform3D into, params string[] meshes)
    {
        foreach (var m in Stage.MeshList(meshes))
        {
            var c = (MeshInstance3D)m.Duplicate();
            c.Visible = true;
            c.CastShadow = GeometryInstance3D.ShadowCastingSetting.Off;
            parent.AddChild(c);
            c.Transform = into * m.GlobalTransform;
        }
    }

    private Node3D Model(Vector3 origin, Vector3 up, Vector3 normal, params string[] meshes)
    {
        var root = new Node3D();
        CopyInto(root, Into(origin, up, normal), meshes);
        return root;
    }

    /// <summary>Call before anything on the casket has moved: the models are copied from the parts as they lie.</summary>
    private void BuildItems()
    {
        // the medallion lies face up in the drawer, turned a little
        var medAt = Stage.B2G(0.012, -0.127, 0.0949);
        var armAt = Stage.B2G(0.02048, -0.13976, 0.0936);
        var into = Into(medAt, medAt - armAt with { Y = medAt.Y }, Vector3.Up);
        var med = new Node3D();
        CopyInto(med, into, "Med_Body");
        var leaf = new Node3D { Name = "Leaf" };
        med.AddChild(leaf);
        CopyInto(leaf, into, "Med_Leaf");
        var arm = new Node3D { Name = "Arm", Position = into * armAt };
        med.AddChild(arm);
        CopyInto(arm, new Transform3D(Basis.Identity, -arm.Position) * into, "Med_Arm");
        _models["medallion"] = med;

        var key = (Node3D)med.Duplicate();
        key.GetNode<Node3D>("Leaf").Basis = new Basis(Vector3.Back, -Mathf.Pi / 2f);
        key.GetNode<Node3D>("Arm").Basis = new Basis(Vector3.Back, Mathf.Pi);
        _models["key"] = key;

        // the eyepiece's glass: clear, with the cold blue it gives to whatever is seen through it
        if (Stage.Meshes.TryGetValue("Eyepiece_Lens", out var lens))
        {
            lens.SetSurfaceOverrideMaterial(0, new StandardMaterial3D
            {
                Transparency = BaseMaterial3D.TransparencyEnum.Alpha,
                AlbedoColor = new Color(0.25f, 0.55f, 1f, 0.34f),
                Roughness = 0.04f,
                Metallic = 0.3f,
                EmissionEnabled = true,
                Emission = new Color(0.25f, 0.55f, 1f),
                EmissionEnergyMultiplier = 0.12f,
            });
        }
        _models["glass"] = Model(Stage.B2G(0.154, -0.042, 0.1872), Vector3.Back, Vector3.Up,
            "Eyepiece_Brass", "Eyepiece_Cup", "Eyepiece_Lens");

        _models["gear12"] = Model(Stage.B2G(0.1395, 0.048, 0.242), Vector3.Up, Vector3.Right, "Gear_Niche");
        _models["gear24"] = Model(Stage.B2G(-0.128, -0.04, 0.0933), Vector3.Forward, Vector3.Up, "Gear24_Web", "Gear24_Collar");
        _models["crank"] = Model(Stage.B2G(-0.11, 0.045, 0.0897), Stage.B2G(-0.6, 0.8, 0.0), Vector3.Up,
            "Crank_Brass", "Crank_Socket", "Crank_Handle");
    }

    public override void _ExitTree()
    {
        foreach (var m in _models.Values)
            m.Free();
        _models.Clear();
    }

    /// <summary>A copy of an item's model, posed and scaled to span the given width.</summary>
    private Node3D Holder(string id, float span)
    {
        var def = Items[id];
        var model = (Node3D)_models[id].Duplicate();
        model.Name = "Model";
        model.Position = -def.Centre;
        var tilt = new Node3D
        {
            Name = "Tilt",
            Basis = new Basis(Vector3.Right, def.Pose.X) * new Basis(Vector3.Up, def.Pose.Y) * new Basis(Vector3.Back, def.Pose.Z),
        };
        tilt.AddChild(model);
        var holder = new Node3D { Scale = Vector3.One * (span / def.Size) };
        holder.AddChild(tilt);
        return holder;
    }

    // ------------------------------------------------------------------------------------------- studio
    /// <summary>A small stage of its own, with its own light, for showing one item against nothing.</summary>
    private (SubViewport vp, Camera3D cam) Studio(Vector2I size)
    {
        var vp = new SubViewport
        {
            Size = size,
            OwnWorld3D = true,
            TransparentBg = true,
            Msaa3D = Viewport.Msaa.Msaa4X,
            RenderTargetUpdateMode = SubViewport.UpdateMode.Once,
        };
        AddChild(vp);
        var sky = new Sky
        {
            SkyMaterial = new ProceduralSkyMaterial
            {
                SkyTopColor = new Color(0.16f, 0.13f, 0.11f),
                SkyHorizonColor = new Color(0.95f, 0.72f, 0.45f),
                GroundHorizonColor = new Color(0.5f, 0.36f, 0.22f),
                GroundBottomColor = new Color(0.03f, 0.025f, 0.02f),
                SunAngleMax = 0f,
            },
        };
        vp.AddChild(new WorldEnvironment
        {
            Environment = new Godot.Environment
            {
                BackgroundMode = Godot.Environment.BGMode.ClearColor,
                Sky = sky,
                AmbientLightSource = Godot.Environment.AmbientSource.Sky,
                AmbientLightEnergy = 0.9f,
                ReflectedLightSource = Godot.Environment.ReflectionSource.Sky,
                TonemapMode = Godot.Environment.ToneMapper.Aces,
                TonemapWhite = 6f,
            },
        });
        var cam = new Camera3D { Fov = 30f, Near = 0.01f, Far = 5f, Position = new Vector3(0f, 0f, 0.32f), Current = true };
        vp.AddChild(cam);
        var key = new DirectionalLight3D { LightColor = new Color(1f, 0.886f, 0.72f), LightEnergy = 2.4f };
        vp.AddChild(key);
        key.LookAtFromPosition(new Vector3(0.6f, 1f, 1f), Vector3.Zero);
        var fill = new DirectionalLight3D { LightColor = new Color(0.6f, 0.74f, 1f), LightEnergy = 0.5f };
        vp.AddChild(fill);
        fill.LookAtFromPosition(new Vector3(-1f, 0.2f, 0.4f), Vector3.Zero);
        return (vp, cam);
    }

    /// <summary>The inventory picture of an item, rendered once from its model.</summary>
    private Texture2D Thumb(string id)
    {
        if (_thumbs.TryGetValue(id, out var have))
            return have;
        var (vp, _) = Studio(new Vector2I(256, 256));
        vp.AddChild(Holder(id, 0.15f));
        return _thumbs[id] = vp.GetTexture();
    }

    private void BuildInspect()
    {
        (_inspectVp, _inspectCam) = Studio(new Vector2I(1600, 900));
        _inspectVp.RenderTargetUpdateMode = SubViewport.UpdateMode.Disabled;
        var layer = new CanvasLayer { Layer = 1 };
        AddChild(layer);
        _veil = new ColorRect { Color = new Color(0.01f, 0.008f, 0.006f, 0f), MouseFilter = Control.MouseFilterEnum.Ignore };
        layer.AddChild(_veil);
        _veil.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect);
        _inspectPic = new TextureRect
        {
            Texture = _inspectVp.GetTexture(),
            ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize,
            StretchMode = TextureRect.StretchModeEnum.Scale,
            MouseFilter = Control.MouseFilterEnum.Ignore,
            Modulate = new Color(1f, 1f, 1f, 0f),
            Visible = false,
        };
        layer.AddChild(_inspectPic);
        _inspectPic.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect);
    }

    // ------------------------------------------------------------------------------------------ in hand
    private void Take(string id, Node3D part = null)
    {
        if (!_flags.Add(id))
            return;
        if (part != null)
            part.Visible = false;
        Play("pickup");
        var def = Items[id];
        Hud.AddItem(id, Thumb(id), id == "glass" ? def.Name + " (L)" : def.Name);
        if (def.Taken != "")
            Hud.Caption(def.Taken);
        _hintLevel = 0;
    }

    /// <summary>Holds an item up to be looked at. Drag to turn it over; click beside it to put it away.</summary>
    public void OpenInspect(string id)
    {
        if (_inspectId != null || !Items.TryGetValue(id, out var def) || Rig.Moving)
            return;
        _held?.Release();
        _held = null;
        _pressed = false;
        _inspectId = id;
        _holder = Holder(id, 0.085f);
        _inspectVp.AddChild(_holder);
        _inspectVp.RenderTargetUpdateMode = SubViewport.UpdateMode.Always;
        _inspectPic.Visible = true;
        _spin = new Vector2(0.35f, 0f);
        if (id == "medallion")
            WireLeaf(_holder.GetNode<Node3D>("Tilt/Model"));
        var tw = CreateTween().SetParallel();
        tw.TweenProperty(_veil, "color:a", 0.88f, 0.5);
        tw.TweenProperty(_inspectPic, "modulate:a", 1f, 0.35);
        Play("whoosh", 0.3f);
        Hud.SetBack(true);
        Hud.Caption($"{def.Name}. {def.Desc}", 9.0);
    }

    public void CloseInspect()
    {
        if (_inspectId == null)
            return;
        _inspectId = null;
        if (_leafGrip != null)
        {
            _grips.Remove(_leafGrip);
            _mechs.Remove(_leaf);
            _leafGrip = null;
        }
        _held = null;
        var holder = _holder;
        _holder = null;
        Hud.SetBack(Rig.View != Rig.Hero);
        var tw = CreateTween().SetParallel();
        tw.TweenProperty(_veil, "color:a", 0f, 0.35);
        tw.TweenProperty(_inspectPic, "modulate:a", 0f, 0.3);
        tw.Chain().TweenCallback(Callable.From(() =>
        {
            holder.QueueFree();
            if (_inspectId == null)
            {
                _inspectVp.RenderTargetUpdateMode = SubViewport.UpdateMode.Disabled;
                _inspectPic.Visible = false;
            }
        }));
    }

    private void SpinHeld(float aboutUp, float aboutRight)
    {
        if (_holder != null)
            _holder.Basis = new Basis(Vector3.Up, aboutUp) * new Basis(Vector3.Right, aboutRight) * _holder.Basis;
    }

    private void UpdateInspect(float dt)
    {
        var size = (Vector2I)GetViewport().GetVisibleRect().Size;
        if (_inspectId == null)
            return;
        if (_inspectVp.Size != size)
            _inspectVp.Size = size;
        if (!_pressed && _held == null)
        {
            SpinHeld(_spin.X * dt, _spin.Y * dt);
            _spin *= Mathf.Exp(-dt * 2.5f);
        }
    }

    /// <summary>True when the pointer is on the thing held up, not beside it.</summary>
    private bool OnHeld(Vector2 at)
    {
        var (o, d) = Ray(at);
        return d.Cross(-o).Length() < 0.052f;
    }

    // ------------------------------------------------------------------------------- 2. the medallion
    private void WireLeaf(Node3D model)
    {
        var leaf = model.GetNode<Node3D>("Leaf");
        var arm = model.GetNode<Node3D>("Arm");
        _leaf = AddMech(new Mech
        {
            MinX = 0.0, MaxX = Math.PI / 2.0, Damping = 9.0, Friction = 2.2, Restitution = 0.0, BounceMin = 0.4,
            DetentPitch = Math.PI / 12.0, DetentStrength = 5.0,
        });
        _leaf.Notched += (_, _) => Play("leaf_tick", 0.7f);
        _leaf.Reached += which =>
        {
            if (which == "max")
                RevealKey(arm);
        };
        _leafGrip = new TurnGrip
        {
            Part = leaf, Mech = _leaf, Frame = model, Centre = Vector3.Zero, Axis = Vector3.Back, Up = Vector3.Up,
            Outer = 0.0186f, Views = new[] { "inspect" },
        };
        _grips.Add(_leafGrip);
    }

    private async void RevealKey(Node3D arm)
    {
        if (!_flags.Add("key"))
            return;
        _leaf.Locked = true;
        _held?.Release();
        _held = null;
        Play("catch_latch");
        await ToSignal(GetTree().CreateTimer(0.25), SceneTreeTimer.SignalName.Timeout);
        Play("whoosh", 0.4f);
        var tw = CreateTween();
        tw.TweenMethod(Callable.From<float>(k =>
        {
            if (IsInstanceValid(arm))
                arm.Basis = new Basis(Vector3.Back, k * Mathf.Pi);
        }), 0f, 1f, 0.9).SetTrans(Tween.TransitionType.Back).SetEase(Tween.EaseType.Out);
        await ToSignal(tw, Tween.SignalName.Finished);
        Play("dial_click", 1f, 0.7f);
        if (_inspectId == "medallion" && IsInstanceValid(arm))
        {
            // the key is longer than the medallion was: draw back a little to show all of it
            var model = arm.GetParent<Node3D>();
            var held = _holder;
            var from = model.Position;
            var to = -Items["key"].Centre;
            var back = CreateTween();
            back.TweenMethod(Callable.From<float>(k =>
            {
                if (!IsInstanceValid(model) || !IsInstanceValid(held))
                    return;
                model.Position = from.Lerp(to, k);
                held.Scale = Vector3.One * Mathf.Lerp(0.085f / Items["medallion"].Size, 0.1f / Items["key"].Size, k);
            }), 0f, 1f, 0.6).SetTrans(Tween.TransitionType.Sine).SetEase(Tween.EaseType.InOut);
        }
        Hud.RemoveItem("medallion");
        Hud.AddItem("key", Thumb("key"), Items["key"].Name);
        if (_inspectId == "medallion")
            _inspectId = "key";
        Hud.Caption($"{Items["key"].Name}. {Items["key"].Desc}", 8.0);
        _hintLevel = 0;
    }
}
