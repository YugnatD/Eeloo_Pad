/****************************************************************************************************
*** Author : Tanguy Dietrich
*** Name : EelooPadSerial.cs
*** Description : Eeloo Pad plugin, serial version (follows the structure of plugin/KSP1):
***   - EelooPadSerial (loaded once at game start, lives for the whole session): reads
***     GameData/EelooPadSerial/config.xml and opens the serial links to the boards,
***   - EelooFlight (in flight): on Unity's main thread, reads the vessel state at the configured
***     rate and hands a binary frame to each link. All KSP API calls stay on the main thread;
***     the links only move bytes (see SerialLink.cs).
*****************************************************************************************************/
using System;
using System.Xml;
using UnityEngine;

namespace EelooPadSerial
{
    [KSPAddon(KSPAddon.Startup.Instantly, true)]
    public class EelooPadSerial : MonoBehaviour
    {
        public static SerialLink Navball;       // null when disabled in the config
        public static float NavballRate = 30;   // frames per second

        void Awake()
        {
            DontDestroyOnLoad(this);
            string path = KSPUtil.ApplicationRootPath + "GameData/EelooPadSerial/config.xml";
            try
            {
                XmlDocument cfg = new XmlDocument();
                cfg.Load(path);
                XmlNode nb = cfg.SelectSingleNode("/config/navball");
                if (nb != null && Text(nb, "enabled", "true") == "true")
                {
                    NavballRate = float.Parse(Text(nb, "rate", "30"), System.Globalization.CultureInfo.InvariantCulture);
                    Navball = new SerialLink("navball", Text(nb, "port", "/dev/ttyACM0"),
                                             int.Parse(Text(nb, "baud", "115200")),
                                             Text(nb, "log", "false") == "true");
                    Navball.Start();
                }
                Debug.Log("[EelooPad] config loaded from " + path);
            }
            catch (Exception e)
            {
                Debug.Log("[EelooPad] cannot load " + path + ": " + e.Message);
            }
        }

        void OnDestroy()
        {
            if (Navball != null) Navball.Stop();
        }

        private static string Text(XmlNode n, string child, string def)
        {
            XmlNode c = n.SelectSingleNode(child);
            return c != null ? c.InnerText.Trim() : def;
        }
    }

    [KSPAddon(KSPAddon.Startup.Flight, false)]
    public class EelooFlight : MonoBehaviour
    {
        private float nextNavball, nextRdv;
        private int tick;
        private RendezvousPacket rdv = new RendezvousPacket();

        void Update()
        {
            if (EelooPadSerial.Navball == null || !EelooPadSerial.Navball.Connected) return;
            if (Time.unscaledTime < nextNavball) return;
            nextNavball = Time.unscaledTime + 1f / EelooPadSerial.NavballRate;
            Vessel v = FlightGlobals.ActiveVessel;
            if (v == null || v.mainBody == null || v.ReferenceTransform == null) return;
            NavballPacket p = NavballData.Read(v);
            EelooPadSerial.Navball.Send(Protocol.Frame(Protocol.TYPE_NAVBALL, p.Payload()));
            // the other views of the same board (chosen in its touch menu); rates keep the 115200 baud
            // USB-UART link below ~60 % (NAVBALL 30 Hz, DOCKING 30 Hz with a target, FLIGHT 15 Hz, RENDEZVOUS 2 Hz)
            tick++;
            if (v.targetObject != null || tick % 30 == 0)
                EelooPadSerial.Navball.Send(Protocol.Frame(Protocol.TYPE_DOCKING, DockingData.Read(v).Payload()));
            if (tick % 2 == 0)
                EelooPadSerial.Navball.Send(Protocol.Frame(Protocol.TYPE_FLIGHT, FlightData.Read(v).Payload()));
            if (Time.unscaledTime >= nextRdv)
            {
                nextRdv = Time.unscaledTime + 0.5f;
                rdv = RendezvousData.Read(v);
            }
            EelooPadSerial.Navball.Send(Protocol.Frame(Protocol.TYPE_RENDEZVOUS, rdv.Payload()));
        }
    }

    public static class NavballData
    {
        /* Vessel state for the navball, in the local frame x = east, y = up, z = north. */
        public static NavballPacket Read(Vessel v)
        {
            CelestialBody body = v.mainBody;
            Vector3d com = v.CoMD;
            Vector3d up = (com - body.position).normalized;
            Vector3d north = Vector3d.Exclude(up, (body.position + (Vector3d)body.transform.up * body.Radius) - com).normalized;
            // world -> local: LookRotation(north, up) has forward = north, up = up, right = east
            Quaternion toLocal = Quaternion.Inverse(Quaternion.LookRotation((Vector3)north, (Vector3)up));

            NavballPacket p = new NavballPacket();
            Transform t = v.ReferenceTransform;               // KSP: up = nose, forward = belly
            p.right = Local(toLocal, t.right);
            p.top = Local(toLocal, -t.forward);
            p.nose = Local(toLocal, t.up);

            // prograde follows the navball speed mode, like KSP's own navball
            ITargetable tgt = v.targetObject;
            int mode = 0;
            Vector3d vel = v.obt_velocity;
            switch (FlightGlobals.speedDisplayMode)
            {
                case FlightGlobals.SpeedDisplayModes.Surface:
                    mode = 1; vel = v.srf_velocity; break;
                case FlightGlobals.SpeedDisplayModes.Target:
                    mode = 2; if (tgt != null) vel = v.obt_velocity - tgt.GetObtVelocity(); break;
            }
            int flags = mode << 5;
            if (vel.sqrMagnitude > 1e-4) { p.prograde = Local(toLocal, vel.normalized); flags |= 1; }

            if (mode == 0)                                    // normal / radial: orbit mode only (as in KSP)
            {
                Vector3d ov = v.obt_velocity, r = com - body.position;
                Vector3d normal = Vector3d.Cross(ov, r).normalized;
                Vector3d radial = Vector3d.Cross(normal, ov).normalized;
                if (normal.sqrMagnitude > 0.5) { p.normal = Local(toLocal, normal); flags |= 2; }
                if (radial.sqrMagnitude > 0.5) { p.radial = Local(toLocal, radial); flags |= 4; }
            }

            if (tgt != null && tgt.GetTransform() != null)
            {
                Vector3d d = (Vector3d)tgt.GetTransform().position - com;
                if (d.sqrMagnitude > 1e-6) { p.target = Local(toLocal, d.normalized); flags |= 8; }
            }

            PatchedConicSolver pcs = v.patchedConicSolver;
            if (pcs != null && pcs.maneuverNodes.Count > 0)
            {
                Vector3d burn = pcs.maneuverNodes[0].GetBurnVector(v.orbit);
                if (burn.sqrMagnitude > 1e-6) { p.maneuver = Local(toLocal, burn.normalized); flags |= 16; }
            }
            p.flags = (byte)flags;
            return p;
        }

        private static Vec3 Local(Quaternion toLocal, Vector3d world)
        {
            Vector3 l = toLocal * (Vector3)world;
            return new Vec3(l.x, l.y, l.z);
        }
    }

    /* Docking gauge, same maths as NavyFish's Docking Port Alignment Indicator
     * (DockingPortAlignmentIndicator.cs, MIT licence, (C) 2014 Bryan Fishman). */
    public static class DockingData
    {
        public static DockingPacket Read(Vessel v)
        {
            DockingPacket p = new DockingPacket();
            ITargetable tgt = v.targetObject;
            if (tgt == null) return p;
            ModuleDockingNode port = FindPort(v, tgt);
            if (port == null || port.GetTransform() == null) { p.flags = 2; return p; }

            // DPAI formulas with Unity's own transform axes (KSP: up = nose, forward = belly, right = right)
            Transform self = v.ReferenceTransform, target = port.GetTransform();
            Vector3 portOut = target.forward.normalized, rollRef = -target.up;

            p.orientX = AngleAroundNormal(-portOut, self.up, self.forward);
            p.orientY = AngleAroundNormal(-portOut, self.up, -self.right);
            p.roll = (360 - AngleAroundNormal(rollRef, self.forward, self.up)) % 360;

            Vector3 targetToOwnship = self.position - target.position;
            p.transX = AngleAroundNormal(targetToOwnship, portOut, self.forward);
            p.transY = AngleAroundNormal(targetToOwnship, portOut, -self.right);
            int negOnBack = (Mathf.Abs(p.transX) >= 90 || Mathf.Abs(p.transY) >= 90) ? -1 : 1;

            Vector3 relVel = (Vector3)FlightGlobals.ship_tgtVelocity;
            float normalVelocity = Vector3.Dot(relVel, portOut);
            p.closureV = -normalVelocity * negOnBack;
            Vector3 transverse = relVel - normalVelocity * portOut;
            p.tvelX = Vector3.Dot(transverse, self.right);
            p.tvelY = Vector3.Dot(transverse, self.forward);  // belly = down on the screen

            p.distance = targetToOwnship.magnitude;
            p.closureD = Vector3.Dot(targetToOwnship, portOut);
            p.flags = 1;
            return p;
        }

        /* the targeted docking port, or (target = vessel) its free port closest to us, like DPAI */
        private static ModuleDockingNode FindPort(Vessel v, ITargetable tgt)
        {
            ModuleDockingNode dn = tgt as ModuleDockingNode;
            if (dn != null) return dn;
            Vessel tv = tgt as Vessel;
            if (tv == null || !tv.loaded) return null;
            ModuleDockingNode best = null;
            float bestD = float.MaxValue;
            Vector3 me = v.ReferenceTransform.position;
            foreach (ModuleDockingNode n in tv.FindPartModulesImplementing<ModuleDockingNode>())
            {
                if (n.GetTransform() == null || n.state == null) continue;
                if (n.state.StartsWith("Docked") || n.state.StartsWith("PreAttached") || n.state == "Disabled") continue;
                float d = (n.GetTransform().position - me).sqrMagnitude;
                if (d < bestD) { bestD = d; best = n; }
            }
            return best;
        }

        private static float AngleSigned(Vector3 v1, Vector3 v2, Vector3 up)
        {
            float a = Vector3.Angle(v1, v2);
            return Vector3.Dot(Vector3.Cross(v1, v2), up) < 0 ? -a : a;
        }

        private static float AngleAroundNormal(Vector3 a, Vector3 b, Vector3 up)
        {
            return AngleSigned(Vector3.Cross(up, a), Vector3.Cross(up, b), up);
        }
    }

    /* FLIGHT frame: surface, engines, orbit, maneuver node (landing / ascent / maneuver / orbit views) */
    public static class FlightData
    {
        public static FlightPacket Read(Vessel v)
        {
            FlightPacket p = new FlightPacket();
            float[] f = p.f;
            CelestialBody body = v.mainBody;
            Orbit o = v.orbit;
            double ut = Planetarium.GetUniversalTime();
            Transform t = v.ReferenceTransform;
            Vector3d com = v.CoMD, up = (com - body.position).normalized;
            Vector3d nose = t.up, top = -t.forward, right = t.right;
            int flags = 1;
            if (v.Landed || v.Splashed) flags |= 2;
            if (body.atmosphere) flags |= 4;
            p.body = body.bodyName.ToUpperInvariant();

            f[FlightPacket.ALT] = (float)v.altitude;
            f[FlightPacket.ALT_RADAR] = (float)v.radarAltitude;
            f[FlightPacket.VSPEED] = (float)v.verticalSpeed;
            f[FlightPacket.HSPEED] = (float)v.horizontalSrfSpeed;
            f[FlightPacket.SRF_SPEED] = (float)v.srfSpeed;

            // horizontal drift in the pilot's frame: forward = the nose when level, the cockpit top
            // when the vessel stands upright (rocket landing), blended in between
            double k = Math.Abs(Vector3d.Dot(nose, up));
            Vector3d fwd = Vector3d.Exclude(up, nose * (1 - k) + top * k).normalized;
            Vector3d rh = Vector3d.Exclude(fwd, Vector3d.Exclude(up, right)).normalized;
            Vector3d hv = Vector3d.Exclude(up, v.srf_velocity);
            f[FlightPacket.DRIFT_R] = (float)Vector3d.Dot(hv, rh);
            f[FlightPacket.DRIFT_F] = (float)Vector3d.Dot(hv, fwd);

            double g = FlightGlobals.getGeeForceAtPosition(com).magnitude;
            f[FlightPacket.GRAVITY] = (float)g;
            f[FlightPacket.MAX_ACCEL] = (float)(MaxThrust(v) / Math.Max(1e-3, v.GetTotalMass()));
            f[FlightPacket.GFORCE] = (float)v.geeForce;
            f[FlightPacket.Q] = (float)v.dynamicPressurekPa;
            f[FlightPacket.ATM] = body.atmosphere ? (float)body.atmosphereDepth : 0;
            f[FlightPacket.PITCH] = (float)(90 - Vector3d.Angle(nose, up));

            f[FlightPacket.AP] = (float)o.ApA;
            f[FlightPacket.PE] = (float)o.PeA;
            f[FlightPacket.T_AP] = (float)o.timeToAp;
            f[FlightPacket.T_PE] = (float)o.timeToPe;
            f[FlightPacket.ECC] = (float)o.eccentricity;
            f[FlightPacket.INC] = (float)o.inclination;
            f[FlightPacket.PERIOD] = (float)o.period;
            f[FlightPacket.TRUE_ANOM] = (float)(o.TrueAnomalyAtUT(ut) * 180 / Math.PI);
            f[FlightPacket.RADIUS] = (float)body.Radius;

            PatchedConicSolver pcs = v.patchedConicSolver;
            if (pcs != null && pcs.maneuverNodes.Count > 0)
            {
                ManeuverNode node = pcs.maneuverNodes[0];
                Vector3d burn = node.GetBurnVector(o);
                flags |= 8;
                f[FlightPacket.NODE_T] = (float)(node.UT - ut);
                f[FlightPacket.NODE_DV] = (float)burn.magnitude;
                f[FlightPacket.NODE_DV_TOTAL] = (float)node.DeltaV.magnitude;
                if (burn.sqrMagnitude > 1e-8)
                {
                    Vector3d b = burn.normalized;
                    f[FlightPacket.BURN_X] = (float)Vector3d.Dot(b, right);
                    f[FlightPacket.BURN_Y] = (float)Vector3d.Dot(b, top);
                    f[FlightPacket.BURN_Z] = (float)Vector3d.Dot(b, nose);
                }
                Orbit n = node.nextPatch;
                if (n != null)
                {
                    if (n.referenceBody == body)
                    {
                        flags |= 16;
                        f[FlightPacket.NEXT_PE] = (float)n.PeA;
                        f[FlightPacket.NEXT_ECC] = (float)n.eccentricity;
                        f[FlightPacket.NEXT_AP] = (float)n.ApA;
                        double dl = (n.LAN + n.argumentOfPeriapsis) - (o.LAN + o.argumentOfPeriapsis);
                        f[FlightPacket.NEXT_DLON] = (float)(((dl % 360) + 360) % 360);
                    }
                    else flags |= 32;
                }
            }
            p.flags = (byte)flags;
            return p;
        }

        /* thrust of the running engines at full throttle (kN), with their thrust limiters and the
         * current static pressure */
        private static double MaxThrust(Vessel v)
        {
            double thrust = 0;
            float atm = (float)(v.staticPressurekPa * PhysicsGlobals.KpaToAtmospheres);
            foreach (ModuleEngines e in v.FindPartModulesImplementing<ModuleEngines>())
            {
                if (!e.EngineIgnited || e.flameout || !e.isOperational) continue;
                float isp = e.atmosphereCurve.Evaluate(atm);
                thrust += e.maxFuelFlow * 9.80665 * isp * e.thrustPercentage / 100.0;
            }
            return thrust;
        }
    }

    /* RENDEZVOUS frame: distance to the target over the coming orbit and the closest approach */
    public static class RendezvousData
    {
        public static RendezvousPacket Read(Vessel v)
        {
            RendezvousPacket p = new RendezvousPacket();
            ITargetable tgt = v.targetObject;
            if (tgt == null || tgt.GetTransform() == null) return p;
            p.flags = 1;
            Vector3d d = (Vector3d)tgt.GetTransform().position - v.CoMD;
            Vector3d relV = v.obt_velocity - tgt.GetObtVelocity();
            p.dist = (float)d.magnitude;
            p.relVel = (float)relV.magnitude;
            p.closing = d.sqrMagnitude > 1e-6 ? (float)Vector3d.Dot(relV, d.normalized) : 0;

            Orbit o = v.orbit, to = tgt.GetOrbit();
            if (to == null || to.referenceBody != o.referenceBody) return p;
            p.flags |= 2;
            p.relInc = (float)Vector3d.Angle(o.GetOrbitNormal(), to.GetOrbitNormal());
            double ut = Planetarium.GetUniversalTime();
            double span = o.eccentricity < 1 ? Math.Min(o.period, 30 * 21600.0) : 3600;
            p.span = (float)span;
            for (int i = 0; i < 32; i++) p.curve[i] = (float)Dist(o, to, ut + span * i / 31);

            // closest approach: coarse scan, then golden-section refinement around the best sample
            const int N = 128;
            double best = double.MaxValue, bt = 0;
            for (int i = 0; i <= N; i++)
            {
                double tt = span * i / N, dd = Dist(o, to, ut + tt);
                if (dd < best) { best = dd; bt = tt; }
            }
            double a = Math.Max(0, bt - span / N), b = Math.Min(span, bt + span / N);
            const double gr = 0.6180339887;
            for (int it = 0; it < 30; it++)
            {
                double c = b - gr * (b - a), e = a + gr * (b - a);
                if (Dist(o, to, ut + c) < Dist(o, to, ut + e)) b = e; else a = c;
            }
            double tca = (a + b) / 2;
            p.caTime = (float)tca;
            p.caDist = (float)Dist(o, to, ut + tca);
            p.caVel = (float)(o.getOrbitalVelocityAtUT(ut + tca) - to.getOrbitalVelocityAtUT(ut + tca)).magnitude;
            return p;
        }

        private static double Dist(Orbit a, Orbit b, double ut)
        {
            return (a.getRelativePositionAtUT(ut) - b.getRelativePositionAtUT(ut)).magnitude;
        }
    }
}
