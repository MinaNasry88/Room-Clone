using System;

/// <summary>
/// One-degree-of-freedom mechanism physics, ported from the browser game's mech.js.
///
/// Every dial, drawer, door and crank on the casket is one of these: a mass on a single axis, driven by a
/// "hand spring" while grabbed and by its own forces (detents, return spring, friction, end stops) at all
/// times. That is what gives the parts weight: they lag the finger a little, coast when flicked, notch into
/// their detents and knock against their stops.
/// </summary>
public class Mech
{
    public const double Step = 1.0 / 240.0;

    public double X;
    public double V;
    public double MinX = double.NegativeInfinity;
    public double MaxX = double.PositiveInfinity;
    public double Mass = 1.0;
    public double Damping = 4.0;            // viscous, per unit mass
    public double Friction;                 // Coulomb, force units
    public double Restitution = 0.25;
    public double DetentPitch;
    public double DetentStrength;
    public double DetentOffset;
    public double SpringK;
    public double SpringRest;
    public double Ratchet;                  // pitch of a one-way pawl (x may only grow)
    public double HandK = 5200.0;           // hand spring stiffness, per unit mass
    public double HandC = 140.0;
    public double MaxLead;                  // the hand may not get further from the part than this, either way
    public double BounceMin = 0.05;         // impacts slower than this are dead stops
    public Func<Mech, double> Force;        // extra force
    public bool Locked;
    public bool Grabbed;
    public bool Moving;
    public double Target;
    public int Idx;

    public event Action<double, double> Changed;   // x, v
    public event Action<int, double> Notched;      // crossed into another notch: index, speed
    public event Action<double, string> Limit;     // a real impact with a stop: speed, which
    public event Action<string> Reached;           // arrived at a stop, however gently
    public event Action<double> Settled;           // came to rest, not held

    private string _at = "";
    private double _still;

    /// <summary>Call once after the fields are set.</summary>
    public Mech Ready()
    {
        Target = X;
        Idx = DetentIndex();
        return this;
    }

    public int DetentIndex() =>
        DetentPitch <= 0.0 ? 0 : (int)Math.Round((X - DetentOffset) / DetentPitch, MidpointRounding.AwayFromZero);

    public void Grab()
    {
        Grabbed = true;
        Target = X;
    }

    public void Release() => Grabbed = false;

    public void Kick(double dv) => V += dv;

    public void Unlock(double dv = 0.0)
    {
        Locked = false;
        V += dv;
    }

    public void Put(double nx)
    {
        X = nx;
        V = 0.0;
        Target = nx;
        Idx = DetentIndex();
        Changed?.Invoke(X, 0.0);
    }

    /// <summary>At rest, not held, and in notch <paramref name="want"/> of every <paramref name="modulus"/>.</summary>
    public bool SettledAt(int modulus, int want) =>
        !Grabbed && !Moving && ((Idx % modulus) + modulus) % modulus == want;

    public void Advance(double dt)
    {
        if (Locked)
        {
            V = 0.0;
            return;
        }
        double f = 0.0;
        if (Grabbed)
        {
            // a heavy part comes on at its own pace, and a ratchet's wheel will not go back at all: either way
            // the hand's travel beyond the lead is lost, so that it takes hold again the moment it turns round
            if (MaxLead > 0.0)
                Target = Math.Clamp(Target, X - MaxLead, X + MaxLead);
            // the hand may lean on a stop, but only gently: no chatter against the limits
            double pad = 0.3 * BounceMin * 240.0 / HandK;
            double tgt = Math.Clamp(Target, MinX - pad, MaxX + pad);
            f += Mass * (HandK * (tgt - X) - HandC * V);
        }
        if (DetentPitch > 0.0)
            f -= DetentStrength * Math.Sin((X - DetentOffset) / DetentPitch * Math.Tau);
        if (SpringK > 0.0)
            f -= SpringK * (X - SpringRest);
        if (Force != null)
            f += Force(this);
        f -= Damping * Mass * V;

        // Coulomb friction with sticking
        if (Friction > 0.0)
        {
            if (Math.Abs(V) < 1e-3 && Math.Abs(f) <= Friction)
            {
                f = 0.0;
                V = 0.0;
            }
            else
            {
                f -= Friction * (Math.Abs(V) > 1e-3 ? Math.Sign(V) : Math.Sign(f));
            }
        }

        double px = X;
        V += f / Mass * dt;
        X += V * dt;

        double lo = MinX;
        if (Ratchet > 0.0)
            lo = Math.Max(lo, Math.Floor(px / Ratchet + 1e-6) * Ratchet);
        string at = "";
        if (X < lo)
        {
            double sp = -V;
            X = lo;
            bool hard = sp > BounceMin && Ratchet == 0.0;
            V = hard ? sp * Restitution : 0.0;
            if (hard)
                Limit?.Invoke(sp, "min");
            if (Ratchet == 0.0)
                at = "min";
        }
        else if (X > MaxX)
        {
            double sp = V;
            X = MaxX;
            bool hard = sp > BounceMin;
            V = hard ? -sp * Restitution : 0.0;
            if (hard)
                Limit?.Invoke(sp, "max");
            at = "max";
        }
        if (at != _at)
        {
            _at = at;
            if (at != "")
                Reached?.Invoke(at);
        }

        if (DetentPitch > 0.0)
        {
            int i = DetentIndex();
            if (i != Idx)
            {
                Idx = i;
                Notched?.Invoke(i, Math.Abs(V));
            }
        }

        if (Math.Abs(X - px) > 1e-7)
        {
            Changed?.Invoke(X, V);
            _still = 0.0;
            Moving = true;
        }
        else
        {
            _still += dt;
            if (Moving && !Grabbed && _still > 0.12)
            {
                Moving = false;
                Settled?.Invoke(X);
            }
        }
    }
}
