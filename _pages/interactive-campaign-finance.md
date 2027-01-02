---
layout: article
section: projects
title: "Flip an Election With Spending"
subtitle: "A stylized model of how concentrated political spending shifts electoral outcomes—and how real-time disclosure claws those shifts back."
category: "Interactive · Campaign Finance"
permalink: /interactive-campaign-finance/
return_url: /projects/first-amendment/
return_label: "Truthful Representation"
extra_css:
  - /assets/css/campaign-finance.css
extra_js:
  - /assets/js/campaign-finance.js
header:
  og_image: /assets/images/social/first-amendment.png
  og_image_alt: "Flip an Election With Spending — Interactive campaign finance model by Israel Fulton."
  og_image_width: 1200
  og_image_height: 630
excerpt: "An interactive model: how much spending does it take to flip an election? And how much does real-time disclosure claw back?"
---

Three candidates. Under normal conditions of open discourse, Candidate C wins 40–30–30. Now let one well-capitalized spender saturate the information environment with messages for Candidate A. How much does it take?

Move the slider. Then turn on real-time disclosure and see what changes.

{% include campaign-finance-calculator.html %}

## About this model

This is a deliberately modest model. The persuasion function *δ(s) = α(1 − e<sup>−βs</sup>)* caps the share of the electorate any spender can shift, and shows the diminishing returns that political scientists consistently find. Disclosure multiplies that yield by *(1 − λ)*, modeling the counter-speech and press scrutiny that arrive when spending is visible in real time.

The point of the model is not to predict elections. It is to demonstrate something more modest and harder to argue with: that under conservative parameters, concentrated spending can flip a plurality outcome at a small fraction of what a single 2024 donor actually spent—and that real-time disclosure changes the picture entirely.

A more rigorous version, with formal derivation of the flip threshold and engagement with the doctrinal landscape since *Citizens United*, appears in a forthcoming article summarized on the [Truthful Representation]({{ '/projects/first-amendment/' | relative_url }}) project page. The argument for a non-academic audience lives at *Limiting Factors*.

<div class="cf-links">
  <a href="https://limitingfactors.substack.com/p/campaign-finance-is-securities-fraud">Read the full essay in Limiting Factors →</a>
</div>
