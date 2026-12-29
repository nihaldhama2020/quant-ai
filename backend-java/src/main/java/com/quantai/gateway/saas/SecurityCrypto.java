package com.quantai.gateway.saas;

import com.quantai.gateway.saas.SaasModels.JwtClaims;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.security.SecureRandom;
import java.security.spec.InvalidKeySpecException;
import java.time.Instant;
import java.util.Base64;
import java.util.HexFormat;
import java.util.Optional;
import java.util.UUID;
import javax.crypto.Mac;
import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.PBEKeySpec;
import javax.crypto.spec.SecretKeySpec;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

/**
 * Zero-dependency JDK 21 cryptography helper:
 * - PBKDF2WithHmacSHA256 password hashing (120,000 iterations, random 16-byte salt).
 * - HMAC-SHA256 signed JWT access/refresh tokens.
 * - Constant-time comparison for passwords and payment webhook signatures.
 */
@Component
public class SecurityCrypto {

    private static final int PBKDF2_ITERATIONS = 120_000;
    private static final int HASH_BITS = 256;
    private static final SecureRandom RNG = new SecureRandom();
    private static final Base64.Encoder B64_URL = Base64.getUrlEncoder().withoutPadding();
    private static final Base64.Decoder B64_URL_DEC = Base64.getUrlDecoder();

    private final byte[] jwtSecretBytes;

    public SecurityCrypto(@Value("${QUANT_JWT_SECRET:}") String configuredSecret) {
        if (configuredSecret != null && configuredSecret.trim().length() >= 32) {
            this.jwtSecretBytes = configuredSecret.trim().getBytes(StandardCharsets.UTF_8);
        } else {
            // Generate ephemeral cryptographically strong secret when unset locally.
            // Production deployments MUST supply QUANT_JWT_SECRET (>= 32 bytes).
            byte[] ephemeral = new byte[32];
            RNG.nextBytes(ephemeral);
            this.jwtSecretBytes = ephemeral;
        }
    }

    public String hashPassword(String rawPassword) {
        byte[] salt = new byte[16];
        RNG.nextBytes(salt);
        byte[] hash = pbkdf2(rawPassword, salt, PBKDF2_ITERATIONS, HASH_BITS);
        return PBKDF2_ITERATIONS + "$"
                + Base64.getEncoder().encodeToString(salt) + "$"
                + Base64.getEncoder().encodeToString(hash);
    }

    public boolean verifyPassword(String rawPassword, String storedHash) {
        if (rawPassword == null || storedHash == null) {
            return false;
        }
        String[] parts = storedHash.split("\\$");
        if (parts.length != 3) {
            return false;
        }
        try {
            int iterations = Integer.parseInt(parts[0]);
            byte[] salt = Base64.getDecoder().decode(parts[1]);
            byte[] expected = Base64.getDecoder().decode(parts[2]);
            byte[] actual = pbkdf2(rawPassword, salt, iterations, expected.length * 8);
            return MessageDigest.isEqual(expected, actual);
        } catch (Exception e) {
            return false;
        }
    }

    public String randomToken() {
        byte[] buf = new byte[24];
        RNG.nextBytes(buf);
        return B64_URL.encodeToString(buf);
    }

    public String sha256Hex(String input) {
        try {
            MessageDigest md = MessageDigest.getInstance("SHA-256");
            return HexFormat.of().formatHex(md.digest(input.getBytes(StandardCharsets.UTF_8)));
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException("SHA-256 unavailable", e);
        }
    }

    public String hmacSha256Hex(String payload, String secret) {
        try {
            Mac mac = Mac.getInstance("HmacSHA256");
            mac.init(new SecretKeySpec(secret.getBytes(StandardCharsets.UTF_8), "HmacSHA256"));
            byte[] out = mac.doFinal(payload.getBytes(StandardCharsets.UTF_8));
            return HexFormat.of().formatHex(out);
        } catch (Exception e) {
            throw new IllegalStateException("HMAC calculation failed", e);
        }
    }

    public boolean verifyWebhookSignature(String payload, String signatureHex, String secret) {
        if (payload == null || signatureHex == null || secret == null || secret.isBlank()) {
            return false;
        }
        String expected = hmacSha256Hex(payload, secret);
        return MessageDigest.isEqual(
                expected.toLowerCase().getBytes(StandardCharsets.UTF_8),
                signatureHex.trim().toLowerCase().getBytes(StandardCharsets.UTF_8)
        );
    }

    public String issueJwt(String userId, String email, String role, String tokenType, long ttlSeconds) {
        long now = Instant.now().getEpochSecond();
        long exp = now + ttlSeconds;
        String jti = UUID.randomUUID().toString();
        String headerJson = "{\"alg\":\"HS256\",\"typ\":\"JWT\"}";
        String payloadJson = "{\"jti\":\"" + jti
                + "\",\"sub\":\"" + escapeJson(userId)
                + "\",\"email\":\"" + escapeJson(email)
                + "\",\"role\":\"" + escapeJson(role)
                + "\",\"typ\":\"" + escapeJson(tokenType)
                + "\",\"iat\":" + now
                + ",\"exp\":" + exp + "}";
        String signingInput = B64_URL.encodeToString(headerJson.getBytes(StandardCharsets.UTF_8))
                + "." + B64_URL.encodeToString(payloadJson.getBytes(StandardCharsets.UTF_8));
        String sig = signBytes(signingInput.getBytes(StandardCharsets.UTF_8), jwtSecretBytes);
        return signingInput + "." + sig;
    }

    public Optional<JwtClaims> verifyJwt(String token) {
        if (token == null || token.isBlank()) {
            return Optional.empty();
        }
        String[] parts = token.split("\\.");
        if (parts.length != 3) {
            return Optional.empty();
        }
        try {
            String signingInput = parts[0] + "." + parts[1];
            String expectedSig = signBytes(signingInput.getBytes(StandardCharsets.UTF_8), jwtSecretBytes);
            if (!MessageDigest.isEqual(
                    expectedSig.getBytes(StandardCharsets.UTF_8),
                    parts[2].getBytes(StandardCharsets.UTF_8))) {
                return Optional.empty();
            }
            String payload = new String(B64_URL_DEC.decode(parts[1]), StandardCharsets.UTF_8);
            String sub = extractJsonString(payload, "sub");
            String email = extractJsonString(payload, "email");
            String role = extractJsonString(payload, "role");
            String typ = extractJsonString(payload, "typ");
            long exp = extractJsonLong(payload, "exp");
            if (sub == null || email == null || role == null || typ == null || exp < Instant.now().getEpochSecond()) {
                return Optional.empty();
            }
            return Optional.of(new JwtClaims(sub, email, role, typ, exp));
        } catch (Exception e) {
            return Optional.empty();
        }
    }

    private byte[] pbkdf2(String password, byte[] salt, int iterations, int keyBits) {
        try {
            PBEKeySpec spec = new PBEKeySpec(password.toCharArray(), salt, iterations, keyBits);
            SecretKeyFactory skf = SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256");
            return skf.generateSecret(spec).getEncoded();
        } catch (NoSuchAlgorithmException | InvalidKeySpecException e) {
            throw new IllegalStateException("Password hashing failed", e);
        }
    }

    private String signBytes(byte[] input, byte[] key) {
        try {
            Mac mac = Mac.getInstance("HmacSHA256");
            mac.init(new SecretKeySpec(key, "HmacSHA256"));
            return B64_URL.encodeToString(mac.doFinal(input));
        } catch (Exception e) {
            throw new IllegalStateException("JWT signing failed", e);
        }
    }

    private String escapeJson(String s) {
        return s.replace("\\", "\\\\").replace("\"", "\\\"");
    }

    private String extractJsonString(String json, String field) {
        String marker = "\"" + field + "\":\"";
        int idx = json.indexOf(marker);
        if (idx < 0) return null;
        int start = idx + marker.length();
        int end = json.indexOf('"', start);
        return end < 0 ? null : json.substring(start, end);
    }

    private long extractJsonLong(String json, String field) {
        String marker = "\"" + field + "\":";
        int idx = json.indexOf(marker);
        if (idx < 0) return 0;
        int start = idx + marker.length();
        int end = start;
        while (end < json.length() && Character.isDigit(json.charAt(end))) {
            end++;
        }
        return end > start ? Long.parseLong(json.substring(start, end)) : 0;
    }
}
