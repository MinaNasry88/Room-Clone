using System.Collections.Generic;
using System.Linq;
using System.Text.Json;
using Godot;

/// <summary>
/// The room, the table and the casket: loads the meshes exported from Blender, rebuilds their materials from
/// the table in vesper.json, and lights the scene.
///
/// Blender's frame is metres with Z up; Godot's is Y up: (x, y, z) -> (x, z, -y).
/// </summary>
public partial class Stage : Node3D
{
    private const string Tex = "res://assets/textures/";

    /// <summary>Sheets modelled without thickness, seen from both sides.</summary>
    private static readonly string[] TwoSided = { "M_Paper" };

    /// <summary>
    /// Everything that belongs to the casket. These meshes sit on their own light layer, so the moon can reach
    /// them as a soft wash without the window's bars falling across the faces the player has to read.
    /// </summary>
    private static readonly string[] CasketCollections =
        { "Casket", "Lid", "Dial", "Drawer", "DrawerL", "Lock", "Signs", "Back", "Lift", "Orrery", "Items" };

    /// <summary>Engraved plates: the metal, what fills the cutting, how dull each is, how deep the relief reads.</summary>
    private static readonly Dictionary<string, (Color Metal, Color Fill, float Rough, float FillRough, float Groove)> Plates = new()
    {
        // the deck round the well: grained brass, nothing cut
        ["M_DeckPerlage"] = (new Color(0.62f, 0.45f, 0.22f), new Color(0.02f, 0.018f, 0.03f), 0.5f, 0.45f, 0.7f),
        // the lid's underside: a night sky, its ground cut away and filled with blue enamel, the stars left in gilt.
        // (The enamel is kept dull: glossy, it mirrors the lamp-lit table at this angle and the sky goes white.)
        ["M_LidSky"] = (new Color(1.0f, 0.80f, 0.50f), new Color(0.05f, 0.13f, 0.55f), 0.45f, 0.55f, 0.35f),
        // the orrery's table: satin brass, with the orbits, their stations and a ring of signs cut in and inked
        ["M_OrreryBase"] = (new Color(0.66f, 0.47f, 0.23f), new Color(0.004f, 0.003f, 0.006f), 0.5f, 0.6f, 0.15f),
    };

    /// <summary>
    /// Engraved plates of photographic metal, as the Unreal build's instances of M_VesperEngraved: the metal,
    /// its tint, how often its texture repeats, the relief, how dull the metal is, how much of a metal it is
    /// (below 1 it keeps some colour where it mirrors only the dark room, as lacquered brass does), and how
    /// much the enamel shines.
    /// </summary>
    private static readonly Dictionary<string, (string Metal, Vector3 Tint, Vector2 Grain, float Groove, float RoughMul, float MetalAmount, float InkSpecular)> MetalPlates = new()
    {
        // The three dials and the plate they are set in stand a hand from the candle, whose light turns every
        // bright metal the same gold. So they are told apart by how light they are: the dials are frosted
        // silver, pale and dull as a clock's chapter ring, with their signs inked black; the plate is a
        // deeper, satin brass.
        ["M_SignDial"] = ("M_Silvered", new Vector3(1.0f, 0.98f, 0.94f), new Vector2(0.345f, 0.345f), 0.35f, 1.9f, 0.45f, 0.04f),
        ["M_SignPlate"] = ("M_Brass", new Vector3(0.42f, 0.30f, 0.16f), new Vector2(1.5f, 0.75f), 0.0f, 2.2f, 0.78f, 0.05f),
        // the plate behind the wheels: brass with circular graining, nothing cut
        ["M_Perlage"] = ("M_Brass", new Vector3(0.95f, 0.76f, 0.46f), new Vector2(1.56f, 0.84f), 1.0f, 1.5f, 0.9f, 0.08f),
        // the tell-tale above the train: silvered, with its scale and SHUT and OPEN cut in and inked
        ["M_TellTale"] = ("M_Silvered", new Vector3(0.95f, 0.94f, 0.9f), new Vector2(0.47f, 0.235f), 0.35f, 1.0f, 1.0f, 0.08f),
        // the maker's plate: satin brass, "O . M . FECIT" inked on it
        ["M_MakerPlate"] = ("M_Brass", new Vector3(0.95f, 0.76f, 0.46f), new Vector2(0.47f, 0.235f), 0.0f, 2.2f, 0.78f, 0.05f),
    };

    private static readonly string[] NoShadow =
        { "Room_SkyCard", "Candle_Flame", "Spec_Lenses", "Maze_Glass", "Eyepiece_Lens" };

    public const uint LayerRoom = 1;
    public const uint LayerCasket = 2;
    // The casket's polished black wood. It mirrors a lamp as a white-hot patch that blooms like a light of
    // its own (and sparkles in the leather under it), so it takes the lamps' reflections from fainter twins.
    public const uint LayerGloss = 4;

    /// <summary>vesper.json: the numbers Blender wrote down beside the meshes.</summary>
    public JsonElement Data { get; private set; }
    public readonly Dictionary<string, MeshInstance3D> Meshes = new();     // by Blender object name
    public readonly Dictionary<string, Material> Materials = new();

    private Shader _pbr, _engraved, _glass;

    // ------------------------------------------------------------------------------------------ helpers
    public static Vector3 B2G(double x, double y, double z) => new((float)x, (float)z, (float)-y);

    public static Vector3 B2G(JsonElement a) => B2G(a[0].GetDouble(), a[1].GetDouble(), a[2].GetDouble());

    public static double Num(JsonElement e, string key, double fallback) =>
        e.ValueKind == JsonValueKind.Object && e.TryGetProperty(key, out var v) && v.ValueKind == JsonValueKind.Number
            ? v.GetDouble() : fallback;

    public static string Str(JsonElement e, string key, string fallback = "") =>
        e.ValueKind == JsonValueKind.Object && e.TryGetProperty(key, out var v) && v.ValueKind == JsonValueKind.String
            ? v.GetString() : fallback;

    private static bool Has(JsonElement e, string key) =>
        e.ValueKind == JsonValueKind.Object && e.TryGetProperty(key, out _);

    private static float[] Floats(JsonElement a) => a.EnumerateArray().Select(v => (float)v.GetDouble()).ToArray();

    // -------------------------------------------------------------------------------------------- build
    public void Build()
    {
        Data = JsonDocument.Parse(FileAccess.GetFileAsString("res://assets/vesper.json")).RootElement;
        _pbr = GD.Load<Shader>("res://shaders/pbr_tint.gdshader");
        _engraved = GD.Load<Shader>("res://shaders/engraved.gdshader");
        _glass = GD.Load<Shader>("res://shaders/glass.gdshader");
        BuildMaterials();

        var scene = GD.Load<PackedScene>("res://assets/vesper.glb").Instantiate<Node3D>();
        scene.Name = "Vesper";
        AddChild(scene);
        var objects = Data.GetProperty("objects");
        foreach (var node in scene.FindChildren("*", "MeshInstance3D", true, false))
        {
            var m = (MeshInstance3D)node;
            string name = m.Name;
            Meshes[name] = m;
            string collection = objects.TryGetProperty(name, out var info) ? Str(info, "collection") : "";
            m.Layers = CasketCollections.Contains(collection) ? LayerCasket : LayerRoom;
            if (m.Layers == LayerCasket && info.ValueKind == JsonValueKind.Object && info.TryGetProperty("materials", out var mats)
                && mats.EnumerateArray().Any(v => v.GetString() == "M_Ebony"))
                m.Layers = LayerGloss;
            for (int i = 0; i < m.Mesh.GetSurfaceCount(); i++)
            {
                var src = m.Mesh.SurfaceGetMaterial(i);
                if (src != null && Materials.TryGetValue(src.ResourceName, out var mat))
                    m.SetSurfaceOverrideMaterial(i, mat);
            }
            if (NoShadow.Contains(name))
                m.CastShadow = GeometryInstance3D.ShadowCastingSetting.Off;
        }
        BuildLights();
        BuildEnvironment();
    }

    public List<MeshInstance3D> MeshList(params string[] names)
    {
        var list = new List<MeshInstance3D>();
        foreach (string n in names)
        {
            if (Meshes.TryGetValue(n, out var m))
                list.Add(m);
            else
                GD.PushWarning($"Vesper: no mesh named {n}");
        }
        return list;
    }

    // ---------------------------------------------------------------------------------------- materials
    private static Texture2D Texture(string file) =>
        file != "" && ResourceLoader.Exists(Tex + file) ? GD.Load<Texture2D>(Tex + file) : null;

    private ShaderMaterial Pbr(Dictionary<string, string> maps, float[] tint, bool metal, double desat = 0.0,
        double roughMul = 1.0, double normalStrength = 1.0, double coat = 0.0, double coatRough = 0.1)
    {
        var m = new ShaderMaterial { Shader = _pbr };
        m.SetShaderParameter("albedo_tex", Texture(maps.GetValueOrDefault("Color", "")));
        m.SetShaderParameter("rough_tex", Texture(maps.GetValueOrDefault("Roughness", "")));
        m.SetShaderParameter("normal_tex", Texture(maps.GetValueOrDefault("NormalGL", "")));
        if (maps.TryGetValue("Metalness", out string metalMap))
            m.SetShaderParameter("metal_tex", Texture(metalMap));
        m.SetShaderParameter("tint", new Vector3(tint[0], tint[1], tint[2]));
        m.SetShaderParameter("desat", desat);
        m.SetShaderParameter("rough_mul", roughMul);
        m.SetShaderParameter("normal_strength", normalStrength);
        m.SetShaderParameter("metal", metal ? 1.0 : 0.0);
        m.SetShaderParameter("coat", coat);
        m.SetShaderParameter("coat_rough", coatRough);
        return m;
    }

    private ShaderMaterial Pbr(JsonElement e)
    {
        var maps = new Dictionary<string, string>();
        if (e.TryGetProperty("maps", out var mp))
            foreach (var p in mp.EnumerateObject())
                maps[p.Name] = p.Value.GetString();
        float[] tint = Has(e, "tint") ? Floats(e.GetProperty("tint")) : new[] { 1f, 1f, 1f };
        bool metal = e.TryGetProperty("metal", out var mv) && mv.ValueKind == JsonValueKind.True;
        return Pbr(maps, tint, metal, Num(e, "desat", 0.0), Num(e, "rough_mul", 1.0), Num(e, "normal_strength", 1.0),
            Num(e, "coat", 0.0), Num(e, "coat_rough", 0.1));
    }

    private Material Flat(string name, JsonElement e)
    {
        string mask = Str(e, "mask");
        if (mask.StartsWith("T_"))
        {
            var s = new ShaderMaterial { Shader = _engraved };
            s.SetShaderParameter("mask", Texture(mask));
            s.SetShaderParameter("rough", Num(e, "rough", 0.3));
            return s;
        }
        if (mask != "")
        {
            // a plain metal that borrows a photographic set without a table entry of its own
            string src = mask.Split('_')[0];
            var maps = new Dictionary<string, string>();
            foreach (string k in new[] { "Color", "Roughness", "NormalGL", "Metalness" })
            {
                string f = $"{src}_1K-JPG_{k}.{(k == "Color" ? "webp" : "jpg")}";
                if (ResourceLoader.Exists(Tex + f))
                    maps[k] = f;
            }
            return Pbr(maps, new[] { 1.0f, 0.86f, 0.62f }, true, roughMul: 1.4);
        }

        // "unreal" holds the values the Unreal build settled on, where they differ from Blender's
        JsonElement u = e.TryGetProperty("unreal", out var uu) ? uu : default;
        float[] c = Has(u, "color") ? Floats(u.GetProperty("color"))
            : Has(e, "color") ? Floats(e.GetProperty("color")) : new[] { 0.8f, 0.8f, 0.8f, 1f };

        if (Num(e, "transmission", 0.0) > 0.5)
        {
            // clear glass: Godot's lit transparency keeps reflections at full strength, which turns a flat
            // pane milky, so glass has a small shader of its own
            // (The spectacles' lenses are the exception: glass to be looked at, not through. With the clear
            // shader they all but vanish from their wire rims.)
            var g = new ShaderMaterial { Shader = name == "M_ReadingGlass" ? GD.Load<Shader>("res://shaders/glass_seen.gdshader") : _glass };
            g.SetShaderParameter("tint", new Vector3(c[0], c[1], c[2]));
            return g;
        }

        var m = new StandardMaterial3D
        {
            AlbedoColor = new Color(c[0], c[1], c[2]),
            Metallic = (float)Num(u, "metallic", Num(e, "metallic", 0.0)),
            Roughness = (float)Num(u, "rough", Num(e, "rough", 0.5)),
            MetallicSpecular = 0.5f,
        };
        double emit = Num(u, "emit", Num(e, "emit", 0.0));
        if (emit > 0.0)
        {
            float[] ec = !Has(u, "emit") && Has(e, "emit_color") ? Floats(e.GetProperty("emit_color")) : c;
            m.EmissionEnabled = true;
            m.Emission = new Color(ec[0], ec[1], ec[2]);
            m.EmissionEnergyMultiplier = (float)emit;
        }
        if (Num(e, "coat", 0.0) > 0.0)
        {
            m.ClearcoatEnabled = true;
            m.Clearcoat = (float)Num(e, "coat", 0.0);
            m.ClearcoatRoughness = (float)Num(e, "coat_rough", 0.05);
        }
        if (name == "M_Flame" || name == "M_SkyCard")
        {
            m.ShadingMode = BaseMaterial3D.ShadingModeEnum.Unshaded;
            float k = name == "M_SkyCard" ? (float)emit : 6f;
            m.AlbedoColor = new Color(c[0] * k, c[1] * k, c[2] * k);
        }
        return m;
    }

    private void BuildMaterials()
    {
        foreach (var p in Data.GetProperty("materials").EnumerateObject())
        {
            var e = p.Value;
            Material mat = Str(e, "kind") == "tex" ? Pbr(e) : Flat(p.Name, e);
            if (TwoSided.Contains(p.Name) && mat is ShaderMaterial sm)
            {
                sm.Shader = new Shader
                {
                    Code = _pbr.Code.Replace("shader_type spatial;", "shader_type spatial;\nrender_mode cull_disabled;"),
                };
            }
            Materials[p.Name] = mat;
        }

        // polished black wood: a soft, deep polish and not a mirror, which no lamp looks well in
        if (Materials.GetValueOrDefault("M_Ebony") is ShaderMaterial ebony)
        {
            ebony.SetShaderParameter("coat", 0.5);
            ebony.SetShaderParameter("coat_rough", 0.22);
            ebony.SetShaderParameter("rough_mul", 0.45);
        }

        // Engraved plates whose pictures are named in a puzzle's own block of vesper.json: the three dials
        // and their plate, the tell-tale on the back, and the plates the raised lid uncovers. The finishes
        // start from the ones the Unreal build settled on.
        foreach (string block in new[] { "sign_dials", "back", "lift", "orrery" })
        {
            if (!Data.TryGetProperty(block, out var b) || !b.TryGetProperty("masks", out var masks))
                continue;
            foreach (var p in masks.EnumerateObject())
            {
                if (Texture(p.Value.GetString()) is not Texture2D picture)
                    continue;
                if (MetalPlates.TryGetValue(p.Name, out var cut) && Materials.GetValueOrDefault(cut.Metal) is ShaderMaterial metal)
                {
                    // a photographic metal, engraved: it borrows the metal's own textures
                    var e = new ShaderMaterial { Shader = GD.Load<Shader>("res://shaders/engraved_metal.gdshader") };
                    foreach (string name in new[] { "albedo_tex", "rough_tex", "normal_tex", "metal_tex", "normal_strength" })
                        e.SetShaderParameter(name, metal.GetShaderParameter(name));
                    e.SetShaderParameter("rough_mul", cut.RoughMul);
                    e.SetShaderParameter("metal", cut.MetalAmount);
                    e.SetShaderParameter("ink_specular", cut.InkSpecular);
                    e.SetShaderParameter("mask", picture);
                    e.SetShaderParameter("tint", cut.Tint);
                    e.SetShaderParameter("grain", cut.Grain);
                    e.SetShaderParameter("groove", cut.Groove);
                    Materials[p.Name] = e;
                    continue;
                }
                if (!Plates.TryGetValue(p.Name, out var look))
                    continue;
                var s = new ShaderMaterial { Shader = _engraved };
                s.SetShaderParameter("mask", picture);
                s.SetShaderParameter("metal_color", look.Metal);
                s.SetShaderParameter("fill_color", look.Fill);
                s.SetShaderParameter("rough", look.Rough);
                s.SetShaderParameter("fill_rough", look.FillRough);
                s.SetShaderParameter("groove", look.Groove);
                Materials[p.Name] = s;
            }
        }
    }

    // ------------------------------------------------------------------------------------------- lights
    private static void Aim(Node3D n, Vector3 pos, Vector3 dir)
    {
        var up = Mathf.Abs(dir.Normalized().Dot(Vector3.Up)) < 0.98f ? Vector3.Up : Vector3.Forward;
        n.LookAtFromPosition(pos, pos + dir, up);
    }

    private void BuildLights()
    {
        var lights = Data.GetProperty("lights");
        Vector3 Loc(string n) => B2G(lights.GetProperty(n).GetProperty("loc"));
        Vector3 Dir(string n) => B2G(lights.GetProperty(n).GetProperty("dir"));

        // the lamp over the table: the key light, warm, with a soft-edged shadow
        var key = new SpotLight3D { Name = "Key_Lamp" };
        AddChild(key);
        Aim(key, Loc("Key_Lamp"), Dir("Key_Lamp"));
        key.LightColor = new Color(1.0f, 0.78f, 0.55f);
        key.LightEnergy = 15f;
        key.SpotRange = 5f;
        key.SpotAngle = 26f;
        key.SpotAngleAttenuation = 0.6f;
        key.SpotAttenuation = 1.6f;
        key.LightSize = 0.05f;
        key.LightSpecular = 0.5f;
        key.ShadowEnabled = true;
        key.ShadowBias = 0.02f;
        key.ShadowNormalBias = 0.6f;
        key.ShadowBlur = 1.2f;
        // The lamp in full is for the casket's metal and wood. The room takes it from a twin with a faint
        // reflection (and a shadow of its own): seen against the lamp, the table, the leather and the letter
        // went pale under its sheen, and the sheen swept across them as the view turned.
        key.LightCullMask = LayerCasket;
        AddChild(Twin(key, "Key_Lamp_Room", 0.07f, LayerRoom, true));
        AddChild(Twin(key, "Key_Lamp_Gloss", 0.03f));

        // the candle
        var candle = new OmniLight3D { Name = "Candle_Light" };
        AddChild(candle);
        candle.Position = Loc("Candle_Light");
        candle.LightColor = new Color(1.0f, 0.55f, 0.2f);
        candle.LightEnergy = 0.55f;
        candle.LightSpecular = 0.12f;       // it stands a hand from the silvered dials, which would burn out
        candle.OmniRange = 1.6f;
        candle.OmniAttenuation = 1.8f;
        candle.LightSize = 0.008f;
        candle.ShadowEnabled = true;
        candle.ShadowBias = 0.02f;
        candle.LightCullMask = LayerRoom | LayerCasket;
        AddChild(Twin(candle, "Candle_Light_Gloss", 0.012f));

        // a low warm fill from the player's side, so the front face never goes black
        var fill = new SpotLight3D { Name = "Fill" };
        AddChild(fill);
        Aim(fill, Loc("Fill"), Dir("Fill"));
        fill.LightColor = new Color(1.0f, 0.85f, 0.7f);
        fill.LightEnergy = 3.2f;
        fill.SpotRange = 4f;
        fill.SpotAngle = 40f;
        fill.SpotAttenuation = 1f;
        fill.LightSpecular = 0.3f;
        fill.ShadowEnabled = false;

        // the moon through the window. It throws the window's bars across the room and the table, but not
        // across the casket: the casket is lit instead by an unshadowed copy of it, as an even cool wash.
        var moonDir = Dir("Moon_Sun");
        var moon = new DirectionalLight3D { Name = "Moon" };
        AddChild(moon);
        Aim(moon, Vector3.Zero, moonDir);
        moon.LightColor = new Color(0.6f, 0.74f, 1.0f);
        moon.LightEnergy = 1.5f;
        moon.LightAngularDistance = 1.2f;
        moon.ShadowEnabled = true;
        moon.DirectionalShadowMode = DirectionalLight3D.ShadowMode.Parallel4Splits;
        moon.DirectionalShadowMaxDistance = 12f;
        moon.ShadowBias = 0.03f;
        moon.ShadowNormalBias = 1f;
        moon.LightCullMask = LayerRoom;

        var wash = new DirectionalLight3D { Name = "Moon_Wash" };
        AddChild(wash);
        Aim(wash, Vector3.Zero, moonDir);
        wash.LightColor = new Color(0.6f, 0.74f, 1.0f);
        wash.LightEnergy = 0.8f;
        wash.LightSpecular = 0.6f;
        wash.ShadowEnabled = false;
        wash.LightCullMask = LayerCasket;
        AddChild(Twin(wash, "Moon_Wash_Gloss", 0.15f));
    }

    /// <summary>
    /// A lamp again, for some of the scene alone, with its reflection turned down. By default it is for the
    /// polished black wood, which is all but black and so needs no shadow: there is next to no light for a
    /// shadow to take away.
    /// </summary>
    private static Light3D Twin(Light3D lamp, string name, float specular, uint layers = LayerGloss, bool shadow = false)
    {
        var twin = (Light3D)lamp.Duplicate();
        twin.Name = name;
        twin.LightSpecular = specular;
        twin.ShadowEnabled = shadow;
        twin.LightVolumetricFogEnergy = 0f;
        twin.LightCullMask = layers;
        return twin;
    }

    private void BuildEnvironment()
    {
        var env = new Godot.Environment
        {
            BackgroundMode = Godot.Environment.BGMode.Color,
            BackgroundColor = new Color(0.002f, 0.003f, 0.006f),
            AmbientLightSource = Godot.Environment.AmbientSource.Color,
            AmbientLightColor = new Color(0.32f, 0.36f, 0.5f),
            AmbientLightEnergy = 0.12f,
            ReflectedLightSource = Godot.Environment.ReflectionSource.Bg,
            TonemapMode = Godot.Environment.ToneMapper.Aces,
            TonemapExposure = 1f,
            TonemapWhite = 6f,
            SsaoEnabled = true,
            SsaoRadius = 0.06f,
            SsaoIntensity = 1.6f,
            SsilEnabled = true,
            SsilRadius = 0.4f,
            SdfgiEnabled = true,
            SdfgiMinCellSize = 0.02f,
            SdfgiCascades = 4,
            SdfgiUseOcclusion = true,
            SdfgiEnergy = 1f,
            SsrEnabled = true,
            SsrMaxSteps = 96,
            GlowEnabled = true,
            GlowIntensity = 0.28f,
            GlowBloom = 0.03f,
            GlowHdrThreshold = 1.8f,
            GlowHdrLuminanceCap = 6f,
            VolumetricFogEnabled = true,
            VolumetricFogDensity = 0.02f,
            VolumetricFogAlbedo = new Color(0.8f, 0.86f, 1.0f),
            VolumetricFogLength = 12f,
            VolumetricFogAmbientInject = 0f,
        };
        AddChild(new WorldEnvironment { Environment = env });

        // Fine bright detail (the graining, the knurling, the leather's grain under the lamp) sparkled and
        // crawled as the view turned. Blending each frame with the last halves that; the edge-smoothing
        // filter is dropped in its place, since the two together only soften the picture.
        var view = GetViewport();
        view.UseTaa = true;
        view.ScreenSpaceAA = Viewport.ScreenSpaceAAEnum.Disabled;

        // what the brass reflects: the room, captured once
        var probe = new ReflectionProbe { Name = "RoomProbe" };
        AddChild(probe);
        probe.Position = new Vector3(0f, 0.55f, 0.2f);
        probe.Size = new Vector3(5.7f, 3.3f, 5.4f);
        probe.OriginOffset = new Vector3(0f, -0.1f, 0.5f);
        probe.BoxProjection = true;
        probe.Interior = true;
        probe.UpdateMode = ReflectionProbe.UpdateModeEnum.Once;
        probe.AmbientMode = ReflectionProbe.AmbientModeEnum.Disabled;
        probe.Intensity = 1f;
    }
}
