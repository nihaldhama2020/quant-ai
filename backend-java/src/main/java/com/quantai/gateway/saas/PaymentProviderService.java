package com.quantai.gateway.saas;

import java.util.Map;
import java.util.UUID;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

/**
 * Payment-provider abstraction (sandbox-ready for Razorpay & Stripe).
 *
 * Strictly zero hardcoded credentials. Live payments are NEVER activated
 * unless explicit production credentials are supplied and approved.
 */
@Service
public class PaymentProviderService {

    private final SecurityCrypto crypto;
    private final String defaultProvider;
    private final String razorpayKeyId;
    private final String razorpayKeySecret;
    private final String razorpayWebhookSecret;
    private final String stripeSecretKey;
    private final String stripeWebhookSecret;

    public PaymentProviderService(
            SecurityCrypto crypto,
            @Value("${PAYMENT_PROVIDER:razorpay}") String defaultProvider,
            @Value("${RAZORPAY_KEY_ID:}") String razorpayKeyId,
            @Value("${RAZORPAY_KEY_SECRET:}") String razorpayKeySecret,
            @Value("${RAZORPAY_WEBHOOK_SECRET:}") String razorpayWebhookSecret,
            @Value("${STRIPE_SECRET_KEY:}") String stripeSecretKey,
            @Value("${STRIPE_WEBHOOK_SECRET:}") String stripeWebhookSecret
    ) {
        this.crypto = crypto;
        this.defaultProvider = defaultProvider;
        this.razorpayKeyId = razorpayKeyId;
        this.razorpayKeySecret = razorpayKeySecret;
        this.razorpayWebhookSecret = razorpayWebhookSecret;
        this.stripeSecretKey = stripeSecretKey;
        this.stripeWebhookSecret = stripeWebhookSecret;
    }

    public boolean isProviderConfigured(String provider) {
        String p = (provider == null || provider.isBlank() ? defaultProvider : provider).toLowerCase();
        if ("stripe".equals(p)) {
            return stripeSecretKey != null && !stripeSecretKey.isBlank();
        }
        return razorpayKeyId != null && !razorpayKeyId.isBlank()
                && razorpayKeySecret != null && !razorpayKeySecret.isBlank();
    }

    public Map<String, Object> createSandboxCheckout(String provider, String userId, String planCode, int amountInr) {
        String p = (provider == null || provider.isBlank() ? defaultProvider : provider).toLowerCase();
        boolean configured = isProviderConfigured(p);
        String sessionId = "sandbox_" + p + "_" + UUID.randomUUID().toString().substring(0, 12);

        return Map.of(
                "provider", p,
                "mode", configured ? "configured" : "sandbox_unconfigured",
                "live_payments_enabled", false,
                "configured", configured,
                "checkout_session_id", sessionId,
                "plan_code", planCode,
                "amount_inr", amountInr,
                "currency", "INR",
                "user_id", userId,
                "message", configured
                        ? "Provider keys detected in sandbox mode. Complete verification before enabling live billing."
                        : "Payment provider credentials are not configured. Returning honest sandbox checkout metadata only — no charge occurred."
        );
    }

    public boolean verifyWebhook(String provider, String rawPayload, String signatureHeader) {
        String p = (provider == null ? defaultProvider : provider).toLowerCase();
        String secret = "stripe".equals(p) ? stripeWebhookSecret : razorpayWebhookSecret;
        return crypto.verifyWebhookSignature(rawPayload, signatureHeader, secret);
    }
}
