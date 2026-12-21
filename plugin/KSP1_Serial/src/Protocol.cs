/****************************************************************************************************
*** Author : Tanguy Dietrich
*** Name : Protocol.cs
*** Description : Binary frames sent to the Eeloo Pad boards over USB serial.
***
***   frame = 0xEE 0x5A | type (1 B) | len (1 B) | payload (len B) | crc8 (1 B)
***   crc8  = CRC-8, polynomial 0x07, init 0x00, over type, len and payload
***   all multi-byte values are little-endian, floats are IEEE-754 single precision
***
***   type 0x01 = NAVBALL (97 bytes), see NavballPacket
***   type 0x02 = DOCKING (41 bytes), see DockingPacket
***   type 0x03 = FLIGHT (137 bytes), see FlightPacket
***   type 0x04 = RENDEZVOUS (161 bytes), see RendezvousPacket
*****************************************************************************************************/
using System.IO;

namespace EelooPadSerial
{
    public static class Protocol
    {
        public const byte SYNC0 = 0xEE, SYNC1 = 0x5A;
        public const byte TYPE_NAVBALL = 0x01;
        public const byte TYPE_DOCKING = 0x02;
        public const byte TYPE_FLIGHT = 0x03;
        public const byte TYPE_RENDEZVOUS = 0x04;

        public static byte Crc8(byte[] data, int offset, int count)
        {
            byte crc = 0;
            for (int i = offset; i < offset + count; i++)
            {
                crc ^= data[i];
                for (int b = 0; b < 8; b++)
                    crc = (byte)((crc & 0x80) != 0 ? (crc << 1) ^ 0x07 : crc << 1);
            }
            return crc;
        }

        public static byte[] Frame(byte type, byte[] payload)
        {
            byte[] f = new byte[payload.Length + 5];
            f[0] = SYNC0; f[1] = SYNC1; f[2] = type; f[3] = (byte)payload.Length;
            System.Array.Copy(payload, 0, f, 4, payload.Length);
            f[f.Length - 1] = Crc8(f, 2, payload.Length + 2);
            return f;
        }
    }

    /* NAVBALL payload (97 bytes). All vectors are unit vectors in the vessel's local frame
     * x = east, y = up, z = north (the navball frame of the ESP32-P4 firmware):
     *   u8      flags   bit0 prograde, bit1 normal, bit2 radial, bit3 target, bit4 maneuver valid,
     *                   bits 5-6 navball speed mode (0 orbit, 1 surface, 2 target)
     *   float3  right, top, nose      vessel axes (right wing, top of the cockpit, nose)
     *   float3  prograde, normal, radialOut, target, maneuver
     * Retrograde, anti-normal, radial in and anti-target are drawn opposite by the board. */
    public struct NavballPacket
    {
        public byte flags;
        public Vec3 right, top, nose, prograde, normal, radial, target, maneuver;

        public byte[] Payload()
        {
            MemoryStream ms = new MemoryStream(97);
            BinaryWriter w = new BinaryWriter(ms);
            w.Write(flags);
            foreach (Vec3 v in new[] { right, top, nose, prograde, normal, radial, target, maneuver })
            {
                w.Write(v.x); w.Write(v.y); w.Write(v.z);
            }
            w.Flush();
            return ms.ToArray();
        }
    }

    /* DOCKING payload (41 bytes): the docking alignment gauge of the navball board, values computed
     * like NavyFish's Docking Port Alignment Indicator (see DockingData):
     *   u8     flags        bit0 target docking port valid (the values below are meaningful),
     *                       bit1 a target is set but has no usable docking port
     *   float  transX, transY      translation deviation (deg): where we are seen from the target port axis
     *   float  orientX, orientY    orientation deviation (deg): our axis versus the target port axis
     *   float  roll                relative roll (deg, 0..360)
     *   float  tvelX, tvelY        transverse velocity (m/s), our right / down axes
     *   float  closureV            closing speed along the port axis (m/s, > 0 = approaching)
     *   float  closureD            distance along the port axis (m)
     *   float  distance            distance between the ports (m) */
    public struct DockingPacket
    {
        public byte flags;
        public float transX, transY, orientX, orientY, roll, tvelX, tvelY, closureV, closureD, distance;

        public byte[] Payload()
        {
            MemoryStream ms = new MemoryStream(41);
            BinaryWriter w = new BinaryWriter(ms);
            w.Write(flags);
            foreach (float f in new[] { transX, transY, orientX, orientY, roll, tvelX, tvelY, closureV, closureD, distance })
                w.Write(f);
            w.Flush();
            return ms.ToArray();
        }
    }

    /* FLIGHT payload (137 bytes): data of the landing, ascent, maneuver and orbit views.
     *   u8 flags  bit0 valid, bit1 landed/splashed, bit2 body has an atmosphere, bit3 maneuver node,
     *             bit4 orbit after the node valid (same body), bit5 the orbit after the node leaves the SOI
     *   char[8] body name (ASCII, zero padded)
     *   32 floats, in this order (firmware: flight_data_t in views.h):
     *   alt, altRadar (m), vSpeed, hSpeed, srfSpeed (m/s), driftRight, driftFwd (m/s, horizontal surface
     *   velocity in the vessel frame), gravity, maxAccel (m/s^2), gForce, qKpa, atmHeight (m), pitch (deg),
     *   ap, pe (m), tAp, tPe (s), ecc, inc (deg), period (s), trueAnomaly (deg), bodyRadius (m),
     *   nodeT (s), nodeDv, nodeDvTotal (m/s), burnX, burnY, burnZ (unit, vessel right / top / nose),
     *   nextPe (m), nextEcc, nextDlon (deg, periapsis rotation), nextAp (m) */
    public class FlightPacket
    {
        public byte flags;
        public string body = "";
        public float[] f = new float[32];
        public const int ALT = 0, ALT_RADAR = 1, VSPEED = 2, HSPEED = 3, SRF_SPEED = 4, DRIFT_R = 5, DRIFT_F = 6,
            GRAVITY = 7, MAX_ACCEL = 8, GFORCE = 9, Q = 10, ATM = 11, PITCH = 12,
            AP = 13, PE = 14, T_AP = 15, T_PE = 16, ECC = 17, INC = 18, PERIOD = 19, TRUE_ANOM = 20, RADIUS = 21,
            NODE_T = 22, NODE_DV = 23, NODE_DV_TOTAL = 24, BURN_X = 25, BURN_Y = 26, BURN_Z = 27,
            NEXT_PE = 28, NEXT_ECC = 29, NEXT_DLON = 30, NEXT_AP = 31;

        public byte[] Payload()
        {
            MemoryStream ms = new MemoryStream(137);
            BinaryWriter w = new BinaryWriter(ms);
            w.Write(flags);
            for (int i = 0; i < 8; i++)
            {
                char c = i < body.Length ? body[i] : '\0';
                w.Write((byte)(c < 128 ? c : '?'));
            }
            foreach (float v in f) w.Write(v);
            w.Flush();
            return ms.ToArray();
        }
    }

    /* RENDEZVOUS payload (161 bytes): u8 flags (bit0 target set, bit1 same reference body: closest
     * approach and curve valid), then 40 floats: distance (m), relVel, closing (m/s, > 0 = getting
     * closer), caDist (m), caTime (s from now), caVel (m/s), relInc (deg), span (s), and 32 samples of
     * the distance (m) at t = i * span / 31. */
    public class RendezvousPacket
    {
        public byte flags;
        public float dist, relVel, closing, caDist, caTime, caVel, relInc, span;
        public float[] curve = new float[32];

        public byte[] Payload()
        {
            MemoryStream ms = new MemoryStream(161);
            BinaryWriter w = new BinaryWriter(ms);
            w.Write(flags);
            foreach (float v in new[] { dist, relVel, closing, caDist, caTime, caVel, relInc, span }) w.Write(v);
            foreach (float v in curve) w.Write(v);
            w.Flush();
            return ms.ToArray();
        }
    }

    public struct Vec3
    {
        public float x, y, z;
        public Vec3(float x, float y, float z) { this.x = x; this.y = y; this.z = z; }
    }
}
