using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

/// <summary>The right-hand side of the casket (the cupboard) and the left-hand side (the three dials).</summary>
public partial class Main
{
    private Mech _cover, _door, _keyTurn, _drawerL;
    private readonly Mech[] _signs = new Mech[3];
    private int[] _signCode = { 3, 1, 4 };
    private Node3D _doorPart, _coverPart, _keyPart, _nicheGlass, _nicheGear, _crankPart, _gear24Part, _drawerLPart;
    private Vector3 _keySeat;
    private Aabb _keyhole;

    private async System.Threading.Tasks.Task Wait(double seconds) =>
        await ToSignal(GetTree().CreateTimer(seconds), SceneTreeTimer.SignalName.Timeout);

    // -------------------------------------------------------------------------------- 3. the cupboard
    // A little door on the right-hand side, its keyhole hidden under a brass tear that swings like a
    // pendulum. The folded key goes in once the tear is held aside; a quarter turn draws the bolt and the
    // door springs open on the Vesper Glass and a small wheel.
    private void BuildCupboard()
    {
        var views = new[] { "right", "lock" };
        var outward = Vector3.Right;
        var hinge = Stage.B2G(0.1935, -0.1, 0.23);
        var coverAt = Stage.B2G(0.1929, 0.0, 0.2515);
        var keyAt = Stage.B2G(0.1922, 0.0, 0.2345);

        _nicheGlass = Interact.MakePart(Stage, Stage.B2G(0.154, -0.042, 0.1872),
            Stage.MeshList("Eyepiece_Brass", "Eyepiece_Cup", "Eyepiece_Lens"));
        _nicheGear = Interact.MakePart(Stage, Stage.B2G(0.1395, 0.048, 0.242), Stage.MeshList("Gear_Niche"));

        _doorPart = Interact.MakePart(Stage, hinge, Stage.MeshList(
            "Door_Panel", "Door_Frame", "Door_Brass", "Door_Escutcheon", "Door_Ink"));
        _door = AddMech(new Mech
        {
            MinX = 0.0, MaxX = 1.95, Locked = true, SpringK = 13.0, SpringRest = 1.82, Damping = 3.0,
            Restitution = 0.3, BounceMin = 0.3,
        });
        _door.Limit += (sp, _) => Play("drawer_thunk", Mathf.Clamp((float)sp * 0.4f, 0.1f, 0.7f));
        _frame.Add(() => _doorPart.Basis = new Basis(Vector3.Up, -(float)_door.X));

        // the key, modelled standing in the lock; it waits out of sight until it is brought to the keyhole
        _keyPart = Interact.MakePart(_doorPart, keyAt, Stage.MeshList("Key_Body", "Key_Leaf", "Key_Arm"));
        _keySeat = _keyPart.Position;
        var keyBox = Interact.LocalBounds(_keyPart, 0.012f);
        _keyPart.Visible = false;
        _keyTurn = AddMech(new Mech
        {
            MinX = 0.0, MaxX = Math.PI / 2.0, Damping = 10.0, Friction = 3.5, Restitution = 0.0, BounceMin = 0.4,
            DetentPitch = Math.PI / 8.0, DetentStrength = 6.0, Locked = true,
        });
        _keyTurn.Notched += (_, _) => Play("leaf_tick", 0.6f);
        _keyTurn.Reached += which =>
        {
            if (which == "max")
                OpenCupboard();
        };
        _grips.Add(new TurnGrip
        {
            Part = _keyPart, Mech = _keyTurn, Frame = _doorPart, Centre = _keySeat, Axis = outward, Box = keyBox, Views = views,
        });

        _coverPart = Interact.MakePart(_doorPart, coverAt, Stage.MeshList("Cover_Tear"));
        _cover = AddMech(new Mech
        {
            MinX = -2.05, MaxX = 2.05, Damping = 1.7, Friction = 1.4, Restitution = 0.12, BounceMin = 0.4,
            // a pendulum, with a catch that holds it once it is swung right aside
            Force = m => -60.0 * Math.Sin(m.X) + (Math.Abs(m.X) > 1.75 ? Math.Sign(m.X) * 110.0 : 0.0),
        });
        _cover.Limit += (sp, _) => Play("leaf_tick", Mathf.Clamp((float)sp * 0.2f, 0.2f, 1f));
        _grips.Add(new TurnGrip
        {
            Part = _coverPart, Mech = _cover, Frame = _doorPart, Centre = _coverPart.Position, Axis = outward, Sign = -1.0,
            Box = Interact.LocalBounds(_coverPart, 0.005f), Views = views,
        });

        _keyhole = new Aabb(keyAt - new Vector3(0.004f, 0.017f, 0.014f), new Vector3(0.012f, 0.034f, 0.028f));
        _spots.Add(new Spot { Views = views, On = () => !_flags.Contains("keyIn"), Box = () => _keyhole, Do = TryKeyhole });
        // Caught aside, the tear's own hold still reaches over the middle of the keyhole, and a press there
        // would take the tear again. Once it is aside the heart of the keyhole comes before it.
        var heart = new Aabb(keyAt - new Vector3(0.004f, 0.01f, 0.008f), new Vector3(0.012f, 0.02f, 0.016f));
        _spots.Add(new Spot
        {
            Views = views, First = true, On = () => !_flags.Contains("keyIn") && Math.Abs(_cover.X) > 1.5,
            Box = () => heart, Do = TryKeyhole,
        });

        var glassBox = Interact.Bounds(_nicheGlass).Grow(0.004f);
        var gearBox = Interact.Bounds(_nicheGear).Grow(0.004f);
        _spots.Add(new Spot
        {
            Views = views, First = true, On = () => _door.X > 1.0 && _nicheGlass.Visible, Box = () => glassBox,
            Do = () => Take("glass", _nicheGlass),
        });
        _spots.Add(new Spot
        {
            Views = views, First = true, On = () => _door.X > 1.0 && _nicheGear.Visible, Box = () => gearBox,
            Do = () => Take("gear12", _nicheGear),
        });
    }

    private void TryKeyhole()
    {
        bool aside = Math.Abs(_cover.X) > 1.5;
        if (HasKey)
        {
            if (aside)
                InsertKey();
            else
                Hud.Caption("A brass tear hangs over the keyhole.", 5.0);
        }
        else if (HasMedallion)
        {
            Hud.Caption("The medallion will not go in as it is.", 5.0);
        }
        else
        {
            Hud.Caption(aside ? "A keyhole." : "A brass tear hangs over a keyhole.", 4.0);
        }
    }

    private async void InsertKey()
    {
        if (!_flags.Add("keyIn"))
            return;
        Hud.RemoveItem("key");
        _keyPart.Position = _keySeat + new Vector3(0.24f, -0.07f, -0.06f);
        _keyPart.Visible = true;
        Play("whoosh", 0.3f);
        var tw = CreateTween();
        tw.TweenProperty(_keyPart, "position", _keySeat + Vector3.Right * 0.03f, 0.55)
            .SetTrans(Tween.TransitionType.Cubic).SetEase(Tween.EaseType.Out);
        tw.TweenProperty(_keyPart, "position", _keySeat, 0.35)
            .SetTrans(Tween.TransitionType.Sine).SetEase(Tween.EaseType.InOut);
        await ToSignal(tw, Tween.SignalName.Finished);
        Play("catch_latch", 0.8f);
        _keyTurn.Locked = false;
        Hud.Caption("It fits. Turn it.", 6.0);
        _hintLevel = 0;
    }

    private async void OpenCupboard()
    {
        if (!_flags.Add("door"))
            return;
        _keyTurn.Locked = true;
        _cover.Locked = true;
        _held?.Release();
        _held = null;
        Play("solve_clunk");
        Rig.Shake = 0.0015f;
        await Wait(0.45);
        _door.Unlock();
        Play("whoosh", 0.5f);
        Hud.Caption("The bolt draws back, and the door lets go of its frame.", 7.0);
        _hintLevel = 0;
    }

    // ------------------------------------------------------------------------------ 5. the three dials
    // Three silvered dials on the left-hand side, eight signs on each. The letter gives the three signs,
    // but only under the Vesper Glass. Set them, and the drawer beneath gives up a crank and a great wheel.
    private void BuildSigns()
    {
        var data = Stage.Data.GetProperty("sign_dials");
        var outward = Vector3.Left;
        var views = new[] { "left" };
        var centres = data.GetProperty("dial_centres");
        int[] start = data.GetProperty("start").EnumerateArray().Select(v => v.GetInt32()).ToArray();
        _signCode = data.GetProperty("code").EnumerateArray().Select(v => v.GetInt32()).ToArray();
        string[] names = { "I", "II", "III" };
        for (int i = 0; i < 3; i++)
        {
            int n = i;
            var centre = Stage.B2G(centres[i]);
            var part = Interact.MakePart(Stage, centre, Stage.MeshList(
                $"SignDial_{names[i]}_Disc", $"SignDial_{names[i]}_Rim", $"SignDial_{names[i]}_Knob"));
            // modelled at its starting place: k steps clockwise bring sign k under the pointer
            double x0 = start[i] * Math.PI / 4.0;
            var mech = AddMech(new Mech { X = x0, Damping = 12.0, Friction = 0.4, DetentPitch = Math.PI / 4.0, DetentStrength = 150.0 });
            mech.Notched += (_, sp) => Play("dial_click", Mathf.Clamp(0.4f + (float)sp * 0.15f, 0.35f, 1f), 1f + n * 0.12f);
            mech.Settled += _ => CheckSigns();
            _signs[i] = mech;
            _grips.Add(new TurnGrip { Part = part, Mech = mech, Centre = centre, Axis = outward, Outer = 0.037f, ModelX = x0, Views = views });
        }

        var drawerViews = new[] { "left", "leftdrawer" };
        _drawerLPart = Interact.MakePart(Stage, Stage.B2G(-0.19, 0.0, 0.102), Stage.MeshList(
            "DrawerL_Front", "DrawerL_Knobs", "DrawerL_Tray", "DrawerL_Velvet"));
        var atRest = Interact.Bounds(_drawerLPart);
        _gear24Part = Interact.MakePart(_drawerLPart, Stage.B2G(-0.128, -0.04, 0.0933), Stage.MeshList("Gear24_Web", "Gear24_Collar"));
        _crankPart = Interact.MakePart(_drawerLPart, Stage.B2G(-0.11, 0.045, 0.0897), Stage.MeshList("Crank_Brass", "Crank_Socket", "Crank_Handle"));
        _drawerL = AddMech(new Mech
        {
            MinX = 0.0, MaxX = Stage.Num(data, "drawer_travel", 0.104), Damping = 7.0, Friction = 0.5, Restitution = 0.22, Locked = true,
        });
        _drawerL.Limit += (sp, _) => Play("drawer_thunk", Mathf.Clamp((float)sp * 2.5f, 0.15f, 1f));
        _drawerL.Changed += (x, _) =>
        {
            if (x > 0.05 && _flags.Add("lookedL"))
                Go("leftdrawer", 1.6f);
        };
        var grip = new SlideGrip { Part = _drawerLPart, Mech = _drawerL, Axis = outward, Views = drawerViews };
        grip.Setup(atRest);
        _grips.Add(grip);

        foreach (var (id, part) in new[] { ("crank", _crankPart), ("gear24", _gear24Part) })
        {
            _spots.Add(new Spot
            {
                Views = drawerViews, First = true, On = () => _drawerL.X > 0.01 && part.Visible,
                Cover = Stage.Meshes.GetValueOrDefault("DrawerL_Front"),
                Box = () => Interact.Bounds(part).Grow(0.004f),
                Do = () =>
                {
                    if (_drawerL.X < 0.06)
                        Hud.Caption("The drawer is barely open.", 4.0);
                    else
                        Take(id, part);
                },
            });
        }
    }

    private void CheckSigns()
    {
        if (_flags.Contains("dials"))
            return;
        for (int i = 0; i < 3; i++)
        {
            if (!_signs[i].SettledAt(8, _signCode[i]))
                return;
        }
        SolveSigns();
    }

    private async void SolveSigns()
    {
        _flags.Add("dials");
        foreach (var m in _signs)
            m.Locked = true;
        _held?.Release();
        _held = null;
        for (int i = 0; i < 3; i++)
        {
            await Wait(0.22);
            Play("dial_click", 1f, 0.6f + i * 0.08f);
        }
        await Wait(0.25);
        Play("solve_clunk", 0.9f);
        Rig.Shake = 0.0012f;
        _drawerL.Unlock(0.24);
        Hud.Caption("Three pins fall, one after another.", 7.0);
        _hintLevel = 0;
    }
}
