using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

/// <summary>
/// The lift: what the crank winds. The lid climbs on four lead screws, which turn as they rise, and once it
/// is clear the orrery comes up out of its well beneath it with the sun at its heart waking. The winding is
/// the train's (Main.Back); this file only shows how far it has gone. The numbers are the Unreal build's.
/// </summary>
public partial class Main
{
    private const float PullTime = 2.6f;        // the back view draws off this slowly once the winding starts
    private const float SunEnergy = 0.45f;      // the glow the risen sun throws about the open casket
    private const float CoreGlow = 5f;          // and how bright its heart burns

    private Node3D _lidPart;
    private readonly List<Node3D> _screws = new();
    private float _rise, _lead, _sunk;
    private Vector3 _topPos, _topTgt;
    private float _topLens, _topAt = -1f;
    private OmniLight3D _sun;
    private StandardMaterial3D _sunCore;
    private AudioStreamPlayer _whirr;
    private double _liftLast, _liftSpeed;
    private bool _liftStarted, _lidUp;

    private void BuildLift()
    {
        var lift = Stage.Data.GetProperty("lift");
        _rise = (float)Stage.Num(lift, "rise", 0.215);
        _lead = (float)Stage.Num(lift.GetProperty("screws"), "lead", 0.008);

        // everything that rides the lid: its woodwork and brass, the maze under its glass, the sky on its
        // underside, and the four screws that carry it
        _lidPart = new Node3D { Name = "Lid" };
        Stage.AddChild(_lidPart);
        var riders = Stage.Data.GetProperty("objects").EnumerateObject()
            .Where(p => Stage.Str(p.Value, "collection") == "Lid" || p.Name.StartsWith("Lid_Under"))
            .Select(p => p.Name).ToArray();
        foreach (var m in Stage.MeshList(riders))
            if (m.GetParent() != _trayPart && m.GetParent() != _ballPart)
                m.Reparent(_lidPart);
        _trayPart.Reparent(_lidPart);
        _ballPart.Reparent(_lidPart);
        for (int i = 1; i <= 4; i++)
        {
            if (!Stage.Meshes.TryGetValue($"Lift_Screw_{i}", out var screw))
                continue;
            var axis = (screw.GlobalTransform * screw.GetAabb()).GetCenter();
            _screws.Add(Interact.MakePart(_lidPart, axis, new[] { screw }));
        }

        // the sun at the orrery's heart: dark while the lid is down
        if (Stage.Materials.GetValueOrDefault("M_SunCore") is StandardMaterial3D core)
        {
            _sunCore = core;
            core.AlbedoColor = new Color(1.0f, 0.60f, 0.22f);
            core.Roughness = 0.5f;
            core.EmissionEnabled = true;
            core.Emission = new Color(1.0f, 0.55f, 0.18f);
            core.EmissionEnergyMultiplier = 0f;
        }
        var heart = Stage.Meshes.TryGetValue("Orrery_Core", out var coreMesh)
            ? (coreMesh.GlobalTransform * coreMesh.GetAabb()).GetCenter() : _orrery.GlobalPosition;
        _sun = new OmniLight3D
        {
            Name = "Sun_Glow",
            LightColor = new Color(1.0f, 0.70f, 0.38f),
            LightEnergy = 0f,
            LightSpecular = 0.4f,
            OmniRange = 1.1f,
            OmniAttenuation = 1f,
            LightSize = 0.012f,
            ShadowEnabled = true,
            ShadowBias = 0.02f,
            Visible = false,
        };
        _orrery.AddChild(_sun);
        _sun.GlobalPosition = heart + new Vector3(0f, 0.034f, 0f);     // just over the closed bud, which would smother it

        if (_snd.TryGetValue("lift_whirr", out var whirr) && whirr != null)
        {
            _whirr = new AudioStreamPlayer { Stream = whirr, VolumeDb = -80f };
            AddChild(_whirr);
            _whirr.Finished += () => _whirr.Play();
            _whirr.Play();
        }

        // the back view draws off to here as the winding starts: the crank is still under the hand, and there
        // is room above the casket for the lid to climb into
        Rig.AddView("lift", Stage.B2G(-0.24, 1.22, 0.54), Stage.B2G(0.0, 0.19, 0.37), 35f);
        // under the raised lid, leaning over the orrery's table
        Rig.AddView("orrery", Stage.B2G(0.05, -0.46, 0.62), Stage.B2G(0.0, 0.01, 0.38), 45f);
        var top = Stage.Data.GetProperty("cameras").GetProperty("Cam_Top");
        _topPos = Stage.B2G(top.GetProperty("loc"));
        _topTgt = Stage.B2G(top.GetProperty("target"));
        _topLens = (float)Stage.Num(top, "lens", 50.0);

        // the open casket: a click between the deck and the raised lid leans in over the orrery
        float deck = (float)Stage.Num(lift, "deck_top", 0.33);
        var opening = new Aabb(new Vector3(-0.19f, deck, -0.19f), new Vector3(0.38f, _rise, 0.38f));
        _spots.Add(new Spot
        {
            Views = new[] { Rig.Hero, "front", "right", "left", "back" },
            On = () => _lidUp, Box = () => opening, Do = () => Go("orrery", 1.6f),
        });
        _frame.Add(PoseLift);
    }

    /// <summary>Slow away, quick through the middle, slow home: Unreal's ease in and out, squared.</summary>
    private static float EaseInOut(float t)
    {
        t = Mathf.Clamp(t, 0f, 1f);
        return t < 0.5f ? 2f * t * t : 1f - 2f * (1f - t) * (1f - t);
    }

    private void PoseLift()
    {
        float dt = Mathf.Clamp((float)GetProcessDeltaTime(), 0f, 0.05f);
        float s = (float)_shown;                // how far the train is wound, as the tell-tale's hand shows it

        float h = _rise * EaseInOut(s);
        _lidPart.Position = new Vector3(0f, h, 0f);
        // seen from above a screw turns clockwise, one turn for every lead it climbs
        var turn = new Basis(Vector3.Up, -Mathf.Tau * h / _lead);
        foreach (var screw in _screws)
            screw.Basis = turn;

        // the orrery waits until the lid is clear of it, then follows
        float up = EaseInOut((s - 0.12f) / 0.88f);
        _orrery.Position = _orreryUp - new Vector3(0f, _sunk * (1f - up), 0f);

        float glow = EaseInOut((s - 0.1f) / 0.9f);
        _sun.Visible = glow > 0.001f;
        _sun.LightEnergy = SunEnergy * glow;
        if (_sunCore != null)
            _sunCore.EmissionEnergyMultiplier = CoreGlow * glow;

        // the view down on the lid climbs with it
        if (!Mathf.IsEqualApprox(h, _topAt))
        {
            _topAt = h;
            Rig.AddView("top", _topPos + Vector3.Up * h, _topTgt + Vector3.Up * h, _topLens);
        }

        if (dt > 0.0001f)
            _liftSpeed = Mathf.Lerp(_liftSpeed, Math.Abs(_shown - _liftLast) / dt, 1.0 - Math.Exp(-8.0 * dt));
        _liftLast = _shown;
        if (_whirr != null)
        {
            _whirr.VolumeDb = Mathf.LinearToDb(Mathf.Clamp((float)_liftSpeed * 2.6f, 0.001f, 0.45f));
            _whirr.PitchScale = Mathf.Clamp(0.75f + (float)_liftSpeed * 2f, 0.6f, 1.5f);
        }
    }

    /// <summary>The crank has taken up the weight: the first of the lid's climb.</summary>
    private void LiftStarted()
    {
        _liftStarted = true;
        Play("lift_rumble", 0.8f);
        Rig.Shake = 0.0008f;
        Hud.Caption("Something heavy begins to climb.", 4.0);
        if (Rig.View is "back" or "train")
            Rig.Go("lift", PullTime);
    }

    /// <summary>The lid is home at the top. Step off, and walk round to the front to see the casket open.</summary>
    private async void LidRaised()
    {
        _lidUp = true;
        await Wait(1.1);
        // from now on the whole-casket view stands further off, to hold the raised lid
        Rig.MoveHero(Stage.B2G(0.86, -1.65, 0.74), Stage.B2G(0.03, -0.02, 0.27), 42f);
        if (_inspectId == null)
        {
            if (Rig.View != Rig.Hero)
                Rig.StandBefore("back");
            Rig.Go(Rig.Hero, 2.4f);
            Hud.SetBack(false);
            Play("whoosh", 0.2f);
            float from = Rig.OrbitGoal;
            float to = from - Mathf.Wrap(from, -180f, 180f);        // the front, the short way round
            if (Mathf.Abs(to - from) > 179f)
                to = from - 180f;                                   // from the back: round by the cupboard's side
            for (float t = 0f; t < 1f && !_pressed && Rig.View == Rig.Hero; t += (float)GetProcessDeltaTime() / 5.5f)
            {
                Rig.OrbitGoal = Mathf.Lerp(from, to, Mathf.SmoothStep(0f, 1f, t));
                await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame);
            }
        }
        Hud.Caption("The casket stands open like a lantern. Three small worlds wait inside.", 9.0);
    }

    /// <summary>For testing: the share of the lid's climb that is shown, the lid's height, the orrery's.</summary>
    public string DebugLift() =>
        $"shown={_shown:0.000} lid={_lidPart.Position.Y:0.0000} orrery={_orrery.Position.Y:0.0000} sun={_sun.LightEnergy:0.00} " +
        $"started={_liftStarted} up={_lidUp} view={Rig.View} orbit={Rig.Orbit:0.0}";
}
