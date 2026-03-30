# Metric Framework: Consumer Security Subscription Product

## Goal

The purpose of this framework is to define the key product, business, and guardrail metrics used to evaluate onboarding, activation, retention, premium conversion, and churn for a freemium consumer security product.

This framework is designed to support product decision-making rather than report isolated KPIs.

## Metric Philosophy

The product should not optimize only for short-term conversion. In security products, long-term value depends on helping users activate meaningful protection early and continue using the product in ways that reinforce trust and perceived benefit.

Because of that, the metric framework should balance:

- activation
- retention
- monetization
- customer experience
- telemetry reliability

## North Star Metric

### Protected Retained Users

**Definition:** Users who both activate at least one core protection feature and return within the retention window.

This is stronger than measuring installs or trial starts alone because it combines product value realization with continued engagement.

A more advanced version can be:

### Retained Premium Protected Users

**Definition:** Paid users who activated protection features and remained active after conversion.

This can be used later if the project wants a more monetization-focused north star.

## Metric Hierarchy

### 1. Acquisition Metrics

These describe incoming user volume and composition.

- installs
- install share by channel
- install share by platform
- install share by country

These are useful for segmentation, but not success by themselves.

### 2. Activation Metrics

These measure whether users reach the first meaningful product-value moment.

#### Signup Completion Rate
**Definition:** `signup_complete users / app_install users`

#### Onboarding Completion Rate
**Definition:** `onboarding_complete users / onboarding_start users`

#### First Protection Activation Rate
**Definition:** users who enable at least one core protection feature within the first 3 days / installed users

#### Multi-Feature Activation Rate
**Definition:** users who enable at least 2 core protection features within the first 7 days / installed users

This is an especially important metric because the project hypothesis is that early feature activation drives downstream value.

### 3. Engagement Metrics

These measure whether users continue interacting with the product.

#### D1 Retention
Users with at least one app open 1 day after install.

#### D7 Retention
Users with at least one app open within days 1–7 after install.

#### D30 Retention
Users with at least one app open within days 1–30 after install.

#### Alert Engagement Rate
Users who view a protection or security alert / users with eligible sessions

This helps show whether users are interacting with product value, not just opening the app.

### 4. Monetization Metrics

These measure movement into paid value.

#### Premium Trial Start Rate
`premium_trial_started users / installed users`
or
`premium_trial_started users / onboarding_completed users`

Use the second version when evaluating post-onboarding effectiveness.

#### Trial-to-Paid Conversion Rate
`converted_to_paid users / trial_started users`

#### Paid Subscriber Retention Rate
paid users retained in the chosen window / converted paid users

#### Cancellation Rate
`cancelled paid users / converted paid users`

### 5. Churn Metrics

These are used for modeling and retention strategy.

#### 30-Day Churn
User becomes inactive, cancels, or fails to return within the relevant window, depending on the project definition.

The exact definition should be stated clearly in the modeling notebook.

#### Churn Risk Segment Share
Share of users classified as low, medium, and high churn risk.

This helps translate model outputs into action.

## Guardrail Metrics

Guardrail metrics prevent the team from optimizing one KPI while damaging the broader customer experience.

### Support Contact Rate
users with support ticket / installed users

This helps identify whether onboarding or feature rollout creates confusion or friction.

### Cancellation Rate
already defined above, but should also be monitored as a guardrail in experimentation.

### Error / Telemetry Integrity Rate
Share of users or sessions affected by broken event sequencing, nulls, duplicates, or contamination.

### Experiment Integrity Checks
- sample ratio balance
- event completeness by variant
- no impossible event ordering
- no major assignment leakage

These are especially important when presenting experiment results.

## Primary Metrics by Workstream

### Funnel Analysis
Primary metrics:
- signup completion rate
- onboarding completion rate
- first protection activation rate
- multi-feature activation rate

### A/B Test: Guided Onboarding
Primary metrics:
- onboarding completion rate
- first protection activation rate
- D7 retention
- premium trial start rate
- trial-to-paid conversion rate

Guardrails:
- support contact rate
- cancellation rate
- telemetry completeness
- sample ratio mismatch

### Causal Inference: Advanced Scam Protection Rollout
Primary metrics:
- D30 retention
- premium trial start rate
- paid conversion rate

Secondary metrics:
- alert engagement
- support contact rate

### Churn Modeling
Target:
- 30-day churn or paid cancellation, depending on modeling scope

Key explanatory features:
- onboarding completion
- feature activation count
- early session count
- advanced feature adoption
- support contacts
- trial status
- conversion status
- acquisition channel
- platform

## Suggested Segmentation

Metrics should be cut by the segments most relevant to product decisions.

### Platform
- iOS
- Android
- Windows
- Mac

### Acquisition Channel
- Organic
- Paid Search
- Email
- Referral
- Social

### Experiment Variant
- control
- treatment

### Feature Activation Level
- 0 features
- 1 feature
- 2+ features

### Subscription State
- free
- trial
- paid
- cancelled

## Operational Definitions

To make the project look strong, metric definitions must be consistent and explicit.

### Activated User
A user who enabled at least one core protection feature within the first 3 days.

### Highly Activated User
A user who enabled at least two core protection features within the first 7 days.

### Retained User
A user who recorded at least one return app session within the chosen retention window.

### Churned User
A user who meets the project’s explicit inactivity or cancellation rule. This must be stated clearly in the modeling section.

## Decision Rules

This section is where the framework becomes senior-looking.

### For Guided Onboarding
Recommend rollout only if:
- onboarding completion improves
- first protection activation improves
- D7 retention is neutral or better
- support contact rate does not materially worsen
- downstream monetization is neutral or better

### For Advanced Scam Protection
Recommend broader investment only if:
- rollout shows positive retention or conversion impact
- support burden remains manageable
- telemetry quality is sufficient to trust the estimate

### For Retention Strategy
Prioritize retention interventions for users who:
- complete signup but not onboarding
- complete onboarding but do not activate a protection feature
- start trial but show weak usage signals before conversion window ends

## Final Principle

The project should present metrics in a decision-oriented way:

not
“Here are many KPIs,”

but
“These metrics show whether the product is helping users reach value, whether changes are improving that value, and whether the business is doing so without harming trust or experience.”