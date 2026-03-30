# Business Case: Improving Activation, Retention, and Premium Conversion for a Consumer Security Subscription Product

## Overview

This project simulates the work of a Product Data Scientist supporting a consumer digital security product with a freemium subscription model. The product helps users protect themselves from common online risks such as insecure networks, scam attempts, unsafe browsing, privacy exposure, and device threats.

The app offers a free experience that introduces users to core protection features and a premium tier that unlocks more advanced protection and monitoring. The business depends on helping users experience value early, adopt meaningful protection features, and remain engaged long enough to convert and renew.

This case study focuses on how product analytics, experimentation, causal inference, and predictive modeling can be used to improve product decisions in that environment.

## Product Context

The product includes a guided onboarding flow and a set of protection-oriented features such as:

- Secure VPN
- Scam detection
- Safe browsing
- Identity monitoring
- Device scan and alerts
- Advanced scam protection in the premium experience

The typical user journey is:

1. Install the app
2. Create an account
3. Complete onboarding
4. Enable one or more protection features
5. Start premium trial
6. Convert to paid subscription
7. Retain or churn

A core product challenge is that many users install security products with good intent, but unless they activate protective features quickly and understand the value, they may never build a habit or perceive enough value to subscribe.

## Business Problem

The product team wants to improve long-term customer value by increasing:

- activation of core protection features
- retention in the first 7 to 30 days
- premium trial starts
- trial-to-paid conversion
- paid subscriber retention

However, not every change that improves conversion is necessarily good for the product. A more aggressive onboarding or paywall may increase short-term trial starts while also increasing support burden, confusion, or cancellations.

Because of that, the analytics work must balance growth outcomes with customer experience and product trust.

## Decision Questions

This project is designed to answer four product questions.

### 1. Where are users dropping off in the onboarding and activation funnel?

The team wants to know which steps in the user journey create the largest loss of potential retained customers. This includes signup, onboarding completion, and first protection feature adoption.

### 2. Does guided onboarding improve user activation and downstream business outcomes?

A new onboarding flow is intended to help users activate core protection features earlier. The team wants to know whether this change improves onboarding completion, feature adoption, retention, and conversion without harming customer experience.

### 3. What is the impact of launching advanced scam protection on product outcomes?

The feature is rolled out in phases across platforms rather than through a fully randomized experiment. The team wants a causal estimate of whether this rollout improves retention and premium outcomes.

### 4. Which users are most likely to churn, and what interventions should be prioritized?

The business wants to identify user segments with high churn risk and understand which behaviors or missing actions are most predictive of churn so that retention efforts can be prioritized.

## Stakeholders

This work is intended to support multiple partners.

### Product Manager
Needs evidence on which parts of onboarding and activation should be improved first.

### Growth / Subscription Team
Needs clarity on which behaviors increase trial starts, paid conversion, and renewal likelihood.

### UX Team
Needs insight into whether guided onboarding helps or overwhelms users.

### Engineering / Data Platform
Needs telemetry validation and event quality checks so that product decisions are based on reliable data.

### Leadership
Needs a clear summary of business impact, trade-offs, and recommended next actions.

## Hypothesis

The central hypothesis of this project is:

**Users who activate core protection features early are more likely to retain, start a premium trial, and convert to paid than users who do not experience protection value during onboarding and the first few days of product use.**

A secondary hypothesis is:

**Guided onboarding can improve activation and conversion, but should be evaluated alongside guardrail metrics to ensure it does not create friction or reduce customer trust.**

## Analytical Approach

This case study uses four complementary approaches.

### Product Funnel Analysis
To identify where users drop off and which early actions correlate with downstream success.

### Experimentation
To evaluate whether guided onboarding causes measurable improvements in activation and conversion.

### Causal Inference
To estimate the effect of phased rollout of advanced scam protection when randomization is not available.

### Churn Modeling
To identify which users are most at risk of churn and which features or behaviors most strongly influence that risk.

## Data Scope

The project uses a synthetic but realistically structured telemetry dataset designed to simulate a subscription-based consumer security product. The data includes:

- user profile and acquisition information
- event-level telemetry
- onboarding events
- protection feature adoption events
- premium trial and conversion events
- cancellation outcomes
- repeated app sessions for retention analysis
- support tickets
- phased feature rollout
- controlled telemetry quality issues for validation exercises

The purpose of the simulation is to demonstrate product analytics thinking and methodology in a setting where real proprietary data is unavailable.

## Success Criteria

This project is successful if it can produce defensible recommendations on:

- which activation steps matter most
- whether guided onboarding improves business outcomes
- whether phased rollout of advanced protection created measurable value
- which users are most likely to churn
- what product, growth, and data-quality actions should be prioritized next

## Expected Deliverables

The final project should include:

1. a business-aligned metric framework
2. telemetry quality checks
3. funnel analysis
4. retention analysis
5. experiment readout
6. causal inference analysis
7. churn model with explainability
8. dashboard or stakeholder summary
9. product recommendations with trade-offs and limitations

## Example Recommendation Themes

This project is expected to support recommendations such as:

- reduce friction between signup and onboarding completion
- encourage activation of at least two core protection features in the first three days
- prioritize activation-first onboarding over overly aggressive paywall exposure
- target high-risk users before trial expiration
- improve telemetry reliability before scaling future experimentation

## Limitations

This project uses synthetic telemetry and therefore cannot claim to reproduce real user behavior exactly. The goal is not to imitate proprietary data perfectly, but to demonstrate sound product data science thinking, defensible methodology, and clear communication.

Any causal conclusions depend on the assumptions of the chosen design and should be interpreted as portfolio evidence rather than production truth.