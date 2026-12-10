using System;
using System.Collections.Generic;
using Godot;

/// <summary>
/// What is drawn over the scene: the step-back arrow, the hint button, the inventory slots and the caption.
/// Everything here can be worked with the mouse alone.
/// </summary>
public partial class Hud : CanvasLayer
{
    public event Action BackPressed;
    public event Action HintPressed;
    public event Action<string> SlotPressed;

    private static readonly Color Brass = new(0.78f, 0.6f, 0.3f);
    private static readonly Color Dark = new(0.035f, 0.03f, 0.028f, 0.86f);

    private Label _caption;
    private double _captionUntil;
    private Button _back;
    private Button _hint;
    private VBoxContainer _slots;
    private readonly Dictionary<string, Button> _items = new();
    private double _now;

    public override void _Ready()
    {
        Layer = 2;
        var root = new Control { MouseFilter = Control.MouseFilterEnum.Ignore };
        AddChild(root);
        root.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect);

        _back = Disc("←", "Step back");
        root.AddChild(_back);
        _back.Position = new Vector2(24, 24);
        _back.Pressed += () => BackPressed?.Invoke();
        _back.Visible = false;

        _hint = Disc("?", "Hint");
        root.AddChild(_hint);
        _hint.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.TopRight, Control.LayoutPresetMode.KeepSize, 24);
        _hint.Pressed += () => HintPressed?.Invoke();

        _slots = new VBoxContainer();
        root.AddChild(_slots);
        _slots.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.CenterRight, Control.LayoutPresetMode.Minsize, 24);
        _slots.GrowHorizontal = Control.GrowDirection.Begin;
        _slots.GrowVertical = Control.GrowDirection.Both;
        _slots.AddThemeConstantOverride("separation", 14);
        _slots.MouseFilter = Control.MouseFilterEnum.Ignore;

        _caption = new Label();
        root.AddChild(_caption);
        _caption.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.BottomWide);
        _caption.OffsetLeft = 160;
        _caption.OffsetRight = -160;
        _caption.OffsetTop = -130;
        _caption.OffsetBottom = -50;
        _caption.HorizontalAlignment = HorizontalAlignment.Center;
        _caption.VerticalAlignment = VerticalAlignment.Center;
        _caption.AutowrapMode = TextServer.AutowrapMode.WordSmart;
        _caption.AddThemeFontSizeOverride("font_size", 26);
        _caption.AddThemeColorOverride("font_color", new Color(0.96f, 0.9f, 0.78f));
        _caption.AddThemeColorOverride("font_shadow_color", new Color(0, 0, 0, 0.9f));
        _caption.AddThemeConstantOverride("shadow_offset_x", 0);
        _caption.AddThemeConstantOverride("shadow_offset_y", 2);
        _caption.AddThemeConstantOverride("shadow_outline_size", 8);
        _caption.MouseFilter = Control.MouseFilterEnum.Ignore;
        _caption.Modulate = new Color(1, 1, 1, 0);
    }

    private static StyleBoxFlat Box(Color fill, Color edge, int radius)
    {
        var s = new StyleBoxFlat { BgColor = fill, BorderColor = edge, AntiAliasing = true };
        s.SetBorderWidthAll(2);
        s.SetCornerRadiusAll(radius);
        return s;
    }

    private static void Dress(Button b, Color edge, int radius)
    {
        b.AddThemeStyleboxOverride("normal", Box(Dark, edge, radius));
        b.AddThemeStyleboxOverride("hover", Box(Dark.Lightened(0.08f), Brass.Lightened(0.2f), radius));
        b.AddThemeStyleboxOverride("pressed", Box(Dark.Lightened(0.14f), Brass.Lightened(0.35f), radius));
    }

    private static Button Disc(string glyph, string tip)
    {
        var b = new Button
        {
            Text = glyph,
            TooltipText = tip,
            CustomMinimumSize = new Vector2(56, 56),
            Size = new Vector2(56, 56),
            FocusMode = Control.FocusModeEnum.None,
            MouseDefaultCursorShape = Control.CursorShape.PointingHand,
        };
        b.AddThemeFontSizeOverride("font_size", 28);
        b.AddThemeColorOverride("font_color", Brass.Lightened(0.3f));
        b.AddThemeColorOverride("font_hover_color", new Color(1, 0.92f, 0.75f));
        Dress(b, Brass.Darkened(0.25f), 28);
        return b;
    }

    public void Caption(string text, double seconds = 6.0)
    {
        _caption.Text = text;
        _captionUntil = _now + seconds;
    }

    public void SetBack(bool on) => _back.Visible = on;

    public void AddItem(string item, Texture2D icon, string label)
    {
        if (_items.ContainsKey(item))
            return;
        var b = new Button
        {
            CustomMinimumSize = new Vector2(84, 84),
            FocusMode = Control.FocusModeEnum.None,
            TooltipText = label,
            MouseDefaultCursorShape = Control.CursorShape.PointingHand,
            Icon = icon,
            ExpandIcon = true,
            IconAlignment = HorizontalAlignment.Center,
        };
        Dress(b, Brass.Darkened(0.25f), 42);
        b.Pressed += () => SlotPressed?.Invoke(item);
        _slots.AddChild(b);
        _items[item] = b;
    }

    public void RemoveItem(string item)
    {
        if (_items.Remove(item, out var b))
            b.QueueFree();
    }

    public bool HasItem(string item) => _items.ContainsKey(item);

    /// <summary>The middle of an item's slot on the screen: for the scripted player.</summary>
    public Vector2 SlotCentre(string item) =>
        _items.TryGetValue(item, out var b) ? b.GetGlobalRect().GetCenter() : new Vector2(-100f, -100f);

    public void SetActive(string item, bool on)
    {
        if (_items.TryGetValue(item, out var b))
            b.AddThemeStyleboxOverride("normal", Box(Dark, on ? new Color(0.55f, 0.8f, 1.0f) : Brass.Darkened(0.25f), 42));
    }

    /// <summary>True when the pointer is over a button, so the scene under it is left alone.</summary>
    public bool OverUi() => GetViewport().GuiGetHoveredControl() is Button;

    public override void _Process(double delta)
    {
        _now += delta;
        float want = _now < _captionUntil ? 1f : 0f;
        var c = _caption.Modulate;
        c.A = Mathf.MoveToward(c.A, want, (float)delta * (want > 0.5f ? 4f : 1.5f));
        _caption.Modulate = c;
    }
}
