using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using Godot;

/// <summary>
/// A scripted player, for testing. It plays the game from the letter to the star with the pointer and key
/// events a person makes, pushed through the window so that picking, the grips, the click spots and the
/// inventory buttons all do their own work, and it writes down what each step came to. Nothing here runs
/// unless DebugPlay() is called or the game is started with "-- --play". While it plays, events that are
/// not its own are ignored, so a real pointer over the window cannot disturb it.
/// </summary>
public partial class Main
{
    private const int PlayDevice = 31;          // the device its events carry, to tell them from a person's

    private readonly List<string> _playLog = new();
    private bool _playing;
    private Vector2 _playAt = new(800f, 450f);
    private int _playPass, _playFail;

    public string DebugPlayLog() => string.Join("\n", _playLog);

    public bool DebugPlaying() => _playing;

    /// <summary>What a press at this point of the screen would take hold of, and what a click there would do.</summary>
    public string DebugUnder(Vector2 at)
    {
        var grip = GripUnder(at);
        string held = grip == null ? "nothing" : $"{grip.GetType().Name} #{_grips.IndexOf(grip)}";
        return $"takes hold of {held}; a click does \"{ClickTarget(at)}\"";
    }

    public void DebugPlay() => DebugPlayTo(100);

    /// <summary>Plays only the first stages: 1 the letter, 2 the hours, 3 the medallion, 4 the cupboard, 5 the glass, ...</summary>
    public async void DebugPlayTo(int count)
    {
        if (_playing)
            return;
        _playing = true;
        _playLog.Clear();
        _playPass = _playFail = 0;
        var clock = System.Diagnostics.Stopwatch.StartNew();
        try
        {
            var stages = new (string Name, Func<Task<bool>> Run)[]
            {
                ("the letter", PlayLetter), ("1. the hours", PlayHours), ("2. the medallion", PlayMedallion),
                ("3. the cupboard", PlayCupboard), ("4. the Vesper Glass", PlayGlass), ("5. three dials", PlayDials),
                ("6. the maze", PlayMaze), ("7. the train", PlayTrain), ("8. the crank", PlayWind), ("9. the orrery", PlayOrrery),
            };
            foreach (var (name, run) in stages.Take(count))
            {
                Note($"--- {name}");
                if (!await run())
                {
                    Note($"STOPPED at {name}: view {Rig.View}, pointer {_playAt}");
                    break;
                }
            }
        }
        catch (Exception e)
        {
            Check("the player ran without an error", false, e.Message);
        }
        Note($"DONE: {_playPass} passed, {_playFail} failed, in {clock.Elapsed.TotalSeconds:0} s");
        _playing = false;
    }

    // ------------------------------------------------------------------------------------------ the log
    private bool Check(string what, bool ok, string detail = "")
    {
        if (ok)
            _playPass++;
        else
            _playFail++;
        Note($"{(ok ? "PASS" : "FAIL")}  {what}{(detail == "" ? "" : $"  [{detail}]")}");
        return ok;
    }

    private void Note(string line)
    {
        _playLog.Add(line);
        GD.Print("[play] " + line);
    }

    // --------------------------------------------------------------------------------------- the hands
    private SignalAwaiter Frame() => ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame);

    private async Task Secs(double seconds)
    {
        for (double t = 0.0; t < seconds; t += GetProcessDeltaTime())
            await Frame();
    }

    private async Task<bool> Until(Func<bool> so, double timeout)
    {
        for (double t = 0.0; t < timeout; t += GetProcessDeltaTime())
        {
            if (so())
                return true;
            await Frame();
        }
        return so();
    }

    private Task<bool> Arrive(string view, double timeout = 6.0) => Until(() => Rig.View == view && !Rig.Moving, timeout);

    private void Send(InputEvent e)
    {
        e.Device = PlayDevice;
        GetViewport().PushInput(e, true);
    }

    private void Move(Vector2 to, bool down = false)
    {
        Send(new InputEventMouseMotion
        {
            Position = to, GlobalPosition = to, Relative = to - _playAt, ButtonMask = down ? MouseButtonMask.Left : 0,
        });
        _playAt = to;
    }

    private void Press(bool down, MouseButton button = MouseButton.Left) => Send(new InputEventMouseButton
    {
        Position = _playAt, GlobalPosition = _playAt, ButtonIndex = button, Pressed = down,
        ButtonMask = down && button == MouseButton.Left ? MouseButtonMask.Left : 0,
    });

    private async Task Glide(Vector2 to, double seconds = 0.2, bool down = false)
    {
        var from = _playAt;
        for (double t = 0.0; t < seconds; t += GetProcessDeltaTime())
        {
            Move(from.Lerp(to, (float)(t / seconds)), down);
            await Frame();
        }
        Move(to, down);
        await Frame();
    }

    private async Task ClickAt(Vector2 at)
    {
        await Glide(at);
        await Frame();
        Press(true);
        await Frame();
        await Frame();
        Press(false);
        await Frame();
        await Frame();
    }

    private async Task Scroll(bool inward)
    {
        var wheel = inward ? MouseButton.WheelUp : MouseButton.WheelDown;
        Press(true, wheel);
        await Frame();
        Press(false, wheel);
        await Frame();
    }

    /// <summary>Scrolls out, a step at a time, until the whole casket is in view.</summary>
    private async Task<bool> StepOut()
    {
        for (int i = 0; i < 4 && Rig.View != Rig.Hero; i++)
        {
            await Until(() => !Rig.Moving, 4.0);
            await Scroll(false);
            await Secs(0.2);
            await Until(() => !Rig.Moving, 4.0);
        }
        return Rig.View == Rig.Hero;
    }

    private async Task Tap(Key key)
    {
        Send(new InputEventKey { Keycode = key, PhysicalKeycode = key, Pressed = true });
        await Frame();
        Send(new InputEventKey { Keycode = key, PhysicalKeycode = key, Pressed = false });
        await Frame();
    }

    /// <summary>The screen point at an angle about a turning part, clockwise from its up as its grip reads it.</summary>
    private static Func<double, Vector2> Round(Camera3D cam, Func<Transform3D> frame, Vector3 centre, Vector3 axis, Vector3 up, float r) =>
        a => cam.UnprojectPosition(frame() * (centre + (up * (float)Math.Cos(a) + up.Cross(axis) * (float)Math.Sin(a)) * r));

    /// <summary>Takes hold at one angle and carries the pointer round to another.</summary>
    private async Task Sweep(Func<double, Vector2> at, double from, double by, double speed, Func<bool> done = null, double hold = 0.35)
    {
        await Glide(at(from), 0.25);
        await Frame();
        Press(true);
        await Frame();
        double a = from, end = from + by;
        while (a != end && !(done?.Invoke() ?? false))
        {
            a = Mathf.MoveToward(a, end, speed * GetProcessDeltaTime());
            Move(at(a), true);
            await Frame();
        }
        await Secs(hold);
        Press(false);
        await Frame();
    }

    /// <summary>Takes hold at a point in the scene and draws it along a line there.</summary>
    private async Task Pull(Vector3 from, Vector3 by, double seconds = 1.3)
    {
        await Glide(Rig.UnprojectPosition(from), 0.25);
        await Frame();
        Press(true);
        await Frame();
        for (double t = 0.0; t < seconds; t += GetProcessDeltaTime())
        {
            Move(Rig.UnprojectPosition(from + by * (float)(t / seconds)), true);
            await Frame();
        }
        Move(Rig.UnprojectPosition(from + by), true);
        await Secs(0.4);
        Press(false);
        await Frame();
    }

    private static readonly Func<Transform3D> Still = () => Transform3D.Identity;

    // ------------------------------------------------------------------------------------- the stages
    private async Task<bool> PlayLetter()
    {
        await Secs(1.0);
        await ClickAt(Rig.UnprojectPosition(_letterBox.GetCenter()));
        bool ok = Check("a click on the letter opens it", await Arrive("letter") && _flags.Contains("read"), $"view {Rig.View}");
        await Secs(0.6);
        await ClickAt(new Vector2(800f, 450f));
        return ok & Check("a click folds it away", await Arrive(Rig.Hero));
    }

    private async Task<bool> PlayHours()
    {
        await ClickAt(Rig.UnprojectPosition(new Vector3(0.13f, 0.30f, _casketBox.End.Z)));
        if (!Check("a click on the front of the casket goes to it", await Arrive("front"), $"view {Rig.View}"))
            return false;
        var centre = Stage.B2G(0.0, -0.19, 0.232);
        await Sweep(Round(Rig, Still, centre, Vector3.Back, Vector3.Up, 0.074f), 0.4, Math.PI, 1.6);
        await Until(() => !_ring.Moving, 2.0);
        Check("the ring of the hours turns to the sixth hour", _ring.SettledAt(12, 6), $"notch {_ring.Idx}");
        await Sweep(Round(Rig, Still, centre, Vector3.Back, Vector3.Up, 0.04f), 0.4, 3.0 * Math.PI / 4.0, 1.6);
        if (!Check("the star set on it lets the catch go", await Until(() => _flags.Contains("hours"), 3.0), $"star notch {_star.Idx}"))
            return false;
        await Secs(1.2);

        var drawer = _medallion.GetParent<Node3D>();
        var box = Interact.Bounds(drawer);
        await Pull(new Vector3(box.GetCenter().X + 0.05f, box.GetCenter().Y, box.End.Z), Vector3.Back * 0.1f);
        Check("the drawer under the face pulls open", _drawer.X > 0.06, $"{_drawer.X:0.000} m, view {Rig.View}");
        await Until(() => !Rig.Moving, 4.0);
        await Secs(0.3);
        await ClickAt(Rig.UnprojectPosition(Interact.Bounds(_medallion).GetCenter()));
        return Check("the medallion is taken from it", await Until(() => Hud.HasItem("medallion"), 2.0));
    }

    private async Task<bool> PlayMedallion()
    {
        await Secs(0.4);
        await ClickAt(Hud.SlotCentre("medallion"));
        if (!Check("a click on its slot holds it up", await Until(() => _inspectId == "medallion", 2.0)))
            return false;
        await Secs(2.6);            // it turns a little in the hand at first
        var model = _holder.GetNode<Node3D>("Tilt/Model");
        await Sweep(Round(_inspectCam, () => model.GlobalTransform, Vector3.Zero, Vector3.Back, Vector3.Up, 0.012f),
            0.3, Math.PI / 2.0 + 0.3, 1.2, () => _flags.Contains("key"));
        if (!Check("a quarter turn of its upper leaf unfolds the key",
                await Until(() => _flags.Contains("key") && Hud.HasItem("key"), 4.0), $"leaf at {_leaf.X:0.00} rad"))
            return false;
        await Secs(2.0);
        await ClickAt(new Vector2(170f, 450f));
        return Check("a click beside it puts it away", await Until(() => _inspectId == null, 2.0));
    }

    private async Task<bool> PlayCupboard()
    {
        await Secs(0.5);
        if (!Check("scrolling out steps back from the drawer to the whole casket", await StepOut(), $"view {Rig.View}"))
            return false;
        await ClickAt(Rig.UnprojectPosition(new Vector3(_casketBox.End.X, 0.26f, 0.02f)));
        if (!Check("a click on the right-hand side goes to it", await Arrive("right"), $"view {Rig.View}"))
            return false;
        await Scroll(true);
        Check("scrolling in leans to the lock", await Arrive("lock"), $"view {Rig.View}");

        Func<Transform3D> door = () => _doorPart.GlobalTransform;
        float r = Mathf.Max(0.009f, (Interact.Bounds(_coverPart).GetCenter() - _coverPart.GlobalPosition).Length());
        await Sweep(Round(Rig, door, _coverPart.Position, Vector3.Right, Vector3.Up, r), Math.PI, 2.2, 2.4);
        await Secs(0.8);
        if (!Check("the brass tear swings aside and catches", Math.Abs(_cover.X) > 1.5, $"{_cover.X:0.00} rad"))
            return false;
        await ClickAt(Rig.UnprojectPosition(_doorPart.GlobalTransform * _keySeat));
        if (!Check("a click on the keyhole puts the key in", await Until(() => _flags.Contains("keyIn") && !_keyTurn.Locked, 3.0)))
            return false;
        await Secs(0.3);
        await Sweep(Round(Rig, door, _keySeat, Vector3.Right, Vector3.Up, 0.012f), 0.0, Math.PI / 2.0 + 0.3, 1.2, () => _flags.Contains("door"));
        if (!Check("a quarter turn of the key springs the door",
                await Until(() => _flags.Contains("door") && _door.X > 1.5, 5.0), $"key {_keyTurn.X:0.00} rad, door {_door.X:0.00} rad"))
            return false;
        await Secs(1.0);
        await ClickAt(Rig.UnprojectPosition(Interact.Bounds(_nicheGlass).GetCenter()));
        bool glass = Check("the Vesper Glass is taken from the cupboard", await Until(() => Hud.HasItem("glass"), 2.0));
        await Secs(0.4);
        await ClickAt(Rig.UnprojectPosition(Interact.Bounds(_nicheGear).GetCenter()));
        return glass & Check("and the small wheel", await Until(() => Hud.HasItem("gear12"), 2.0));
    }

    private async Task<bool> PlayGlass()
    {
        await Secs(0.4);
        if (!Check("scrolling out steps back from the lock to the whole casket", await StepOut(), $"view {Rig.View}"))
            return false;
        await ClickAt(Rig.UnprojectPosition(_letterBox.GetCenter()));
        await Arrive("letter");
        await Tap(Key.L);
        await Glide(new Vector2(800f, 520f), 0.6);
        await Secs(1.2);
        bool ok = Check("L raises the glass over the letter", Rig.View == "letter" && _lensOn && _lensR > 0.1f, $"view {Rig.View}, radius {_lensR:0.00}");
        await Tap(Key.L);
        await ClickAt(new Vector2(800f, 450f));
        return ok & Check("and the letter folds away again", await Arrive(Rig.Hero) && !_lensOn);
    }

    private async Task<bool> PlayDials()
    {
        // walk round to the left-hand side: a drag across the room turns the view about the casket
        float need = Mathf.Wrap(-90f - Rig.OrbitGoal, -180f, 180f);
        await Glide(new Vector2(800f + need / 0.44f, 130f), 0.3);
        Press(true);
        await Frame();
        await Glide(new Vector2(800f - need / 0.44f, 130f), 1.4, true);
        Press(false);
        await Secs(1.0);
        Check("a drag across the room walks round the casket", Rig.Facing() == "left", $"facing {Rig.Facing()}, orbit {Rig.Orbit:0}");
        await Scroll(true);
        if (!Check("scrolling in goes to the side faced", await Arrive("left"), $"view {Rig.View}"))
            return false;

        var centres = Stage.Data.GetProperty("sign_dials").GetProperty("dial_centres");
        for (int i = 0; i < 3; i++)
        {
            var dial = _signs[i];
            int want = _signCode[i];
            int steps = ((want - dial.Idx) % 8 + 8) % 8;
            if (steps > 4)
                steps -= 8;
            await Sweep(Round(Rig, Still, Stage.B2G(centres[i]), Vector3.Left, Vector3.Up, 0.025f), 0.5, steps * Math.PI / 4.0, 1.6);
            await Until(() => !dial.Moving, 2.0);
            Check($"dial {i + 1} turns to its sign", dial.Locked || dial.SettledAt(8, want), $"notch {dial.Idx}, wanted {want}");
        }
        if (!Check("the three signs let the pins fall", await Until(() => _flags.Contains("dials"), 3.0)))
            return false;
        await Secs(1.8);

        var box = Interact.Bounds(_drawerLPart);
        await Pull(new Vector3(box.Position.X, box.GetCenter().Y, box.GetCenter().Z + 0.05f), Vector3.Left * 0.1f);
        Check("the drawer beneath them pulls open", _drawerL.X > 0.06, $"{_drawerL.X:0.000} m, view {Rig.View}");
        await Until(() => !Rig.Moving, 4.0);
        await Secs(0.3);
        await ClickAt(Rig.UnprojectPosition(Interact.Bounds(_crankPart).GetCenter()));
        bool crank = Check("the crank is taken from it", await Until(() => Hud.HasItem("crank"), 2.0));
        await Secs(0.4);
        await ClickAt(Rig.UnprojectPosition(Interact.Bounds(_gear24Part).GetCenter()));
        return crank & Check("and the great wheel", await Until(() => Hud.HasItem("gear24"), 2.0));
    }

    private async Task<bool> PlayMaze()
    {
        await Secs(0.4);
        if (!Check("scrolling out steps back from the left drawer to the whole casket", await StepOut(), $"view {Rig.View}"))
            return false;
        await ClickAt(Rig.UnprojectPosition(new Vector3(0.12f, _casketBox.End.Y, 0.12f)));
        if (!Check("a click on the lid looks down on it", await Arrive("top"), $"view {Rig.View}"))
            return false;
        var mid = new Vector3(_maze.Pivot.X, _maze.GlassY, _maze.Pivot.Z);
        await ClickAt(Rig.UnprojectPosition(mid));
        if (!Check("a click on the glass leans over the maze", await Arrive("maze"), $"view {Rig.View}"))
            return false;

        // the tray is tipped by a drag across the glass; the way to pull comes from the game's own solver
        await Glide(Rig.UnprojectPosition(mid), 0.2);
        Press(true);
        await Frame();
        double t = 0.0;
        while (!_maze.Dropped && t < 90.0)
        {
            var (ax, ay) = Steer(_maze);
            var push = new Vector2((float)(ax / TiltAsk), (float)(ay / TiltAsk));
            if (push.Length() > 1f)
                push = push.Normalized();
            Move(Rig.UnprojectPosition(mid + new Vector3(push.X, 0f, -push.Y) * TiltReach), true);
            await Frame();
            t += GetProcessDeltaTime();
        }
        Press(false);
        if (!Check("the ball is steered through the maze to the middle", _maze.Dropped, $"{t:0.0} s, {_maze.Hits} knocks"))
            return false;
        bool open = await Until(() => _flags.Contains("backOpen"), 10.0);
        return Check("it springs the doors on the back, and the view goes round to the train", open && await Arrive("train", 6.0), $"view {Rig.View}");
    }

    private async Task<bool> PlayTrain()
    {
        await Secs(0.6);
        await ClickAt(Hud.SlotCentre("gear24"));
        if (!Check("a click on the great wheel's slot takes it in hand", await Until(() => _inHand == "gear24", 1.5)))
            return false;
        await ClickAt(Rig.UnprojectPosition(_train['A'].Centre));
        await Until(() => _fly != 0, 1.0);
        await Until(() => _fly == 0, 8.0);
        Check("it will not go on the small wheel's spindle", !_train['A'].Placed && Hud.HasItem("gear24"), $"in hand: {_inHand ?? "nothing"}");
        if (_inHand != "gear24")
        {
            await ClickAt(Hud.SlotCentre("gear24"));
            await Until(() => _inHand == "gear24", 1.5);
        }
        await Secs(0.3);
        await ClickAt(Rig.UnprojectPosition(_train['B'].Centre));
        if (!Check("it drops home on its own spindle", await Until(() => _train['B'].Placed && _fly == 0, 8.0)))
            return false;
        await Secs(0.4);
        await ClickAt(Hud.SlotCentre("gear12"));
        await Until(() => _inHand == "gear12", 1.5);
        await ClickAt(Rig.UnprojectPosition(_train['A'].Centre));
        if (!Check("the small wheel drops home and the train is whole",
                await Until(() => _train['A'].Placed && _fly == 0, 8.0) && await Until(() => _flags.Contains("train"), 3.0)))
            return false;
        await Secs(0.4);
        await ClickAt(Hud.SlotCentre("crank"));
        await Until(() => _inHand == "crank", 1.5);
        await ClickAt(Rig.UnprojectPosition(_train['D'].Centre));
        return Check("the crank fits the first wheel's boss", await Until(() => _cranked && _fly == 0, 8.0), $"in hand: {_inHand ?? "nothing"}");
    }

    private async Task<bool> PlayWind()
    {
        await Secs(0.6);
        var at = Round(Rig, Still, _train['D'].Centre, BackOut, Vector3.Up, 0.04f);
        await Glide(at(0.6), 0.25);
        Press(true);
        await Frame();
        double a = 0.6, t = 0.0;
        while (!_wound && t < 30.0)
        {
            double dt = GetProcessDeltaTime();
            a += 4.5 * dt;
            t += dt;
            Move(at(a), true);
            await Frame();
        }
        Press(false);
        if (!Check("winding the crank raises the lid", _wound && _liftStarted, $"{t:0.0} s, {(a - 0.6) / Math.Tau:0.0} turns of the hand, view {Rig.View}"))
            return false;
        bool up = await Until(() => _lidUp && Rig.View == Rig.Hero, 6.0);
        await Secs(7.0);
        return Check("the lid stands open and the view walks round to the front",
            up && Mathf.Abs(_lidPart.Position.Y - _rise) < 0.001f && Rig.Facing() == "front", $"lid up {_lidPart.Position.Y:0.000} m, facing {Rig.Facing()}");
    }

    private async Task<bool> PlayOrrery()
    {
        float deck = (float)Stage.Num(Stage.Data.GetProperty("lift"), "deck_top", 0.33);
        await ClickAt(Rig.UnprojectPosition(new Vector3(0f, deck + _rise * 0.55f, 0f)));
        if (!Check("a click on the open casket leans in over the orrery", await Arrive("orrery"), $"view {Rig.View}"))
            return false;
        await Tap(Key.L);
        await Glide(Rig.UnprojectPosition(_orrery.GlobalPosition + Vector3.Up * _plane), 0.5);
        await Secs(1.6);
        Check("the glass shows the ghosts", _lensOn && _ghostSaid && _ghost > 0.9f, $"ghosts at {_ghost:0.00}");

        for (int i = 0; i < _worlds.Count; i++)
        {
            var w = _worlds[i];
            Func<double, Vector2> at = a => Rig.UnprojectPosition(
                _orrery.GlobalPosition + new Vector3(w.Orbit * (float)Math.Sin(a), _plane, w.Orbit * (float)Math.Cos(a)));
            double from = w.Mech.X;
            await Sweep(at, from, Mathf.Wrap(w.Want * Math.Tau / 12.0 - from, -Math.PI, Math.PI), 1.2);
            await Until(() => !w.Mech.Moving, 2.0);
            Check($"world {i + 1} is pushed round to its ghost", w.Mech.Locked || w.Mech.SettledAt(12, w.Want), $"station {w.Mech.Idx}, wanted {w.Want}");
        }
        if (!Check("with all three home the sun opens and the star rises", await Until(() => _starUp, 8.0), $"finale at {_finaleT:0.0} s"))
            return false;
        Check("the glass is put away for the finale", !_lensOn);
        await Secs(0.5);
        await ClickAt(Rig.UnprojectPosition(_corePart.GlobalPosition));
        if (!Check("a click takes the star", await Until(() => _starTaken, 1.5)))
            return false;
        return Check("the closing card comes up", await Until(() => _ended && _endCard.Visible, 6.0));
    }
}
