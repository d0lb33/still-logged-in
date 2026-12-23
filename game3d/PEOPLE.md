# People

How the city gets real people: drivers, passengers, passers-by near enough to look at, and Jules seen from behind. Research read on 22 December 2026. Three of the sources below were approved and downloaded on the same day; see Credits.

## Recommendation

Keep our own people as the base: one topology, one set of UVs, one skeleton, made in `people/`. Add three permissively licensed sources to it, in this order.

1. **ICT-FaceKit (MIT)** for true head proportions. 100 identity shapes and 53 expression shapes measured from light-stage scans, with eyeballs, teeth, lashes and tear line as separate parts. We fit our topology to blends of it. It has no colour maps, so the skin stays ours.
2. **Blender Studio's Human Base Meshes (CC0)** for hands, feet and body masses.
3. **100STYLE (CC BY 4.0)** for the walk and the idle. No fingers and no sitting in it, so hands and drivers stay hand-posed.

The skin is the gap no free file fills. Every free head scan good enough for a close-up is non-commercial, personal use only, or an identifiable man. The clean ways past our own painted skin are to buy a commercial scan set or to photograph consenting people under crossed polarisers with a signed release.

**The other road is MetaHuman.** It is the most convincing free human there is, with skin, eyes, grooms and a face rig, and Epic's licence page (read only through a search result, because the page sends visitors to a sign-in) says it is free under 1 million USD revenue and may be used "with any engine". It needs an Epic account, Unreal Engine 5.6 or newer (tens of gigabytes) and acceptance of the Unreal EULA, whose page refused my reader. A studio's public question about shipping one in another engine has no answer from Epic. Your decision, not mine.

## Files that were asked for (1, 2 and 3 were approved and used; 4 and 5 were not)

| # | File | Source | Size | Licence | Why |
|---|---|---|---|---|---|
| 1 | `ICT-FaceKit` master as a zip (only `FaceXModel/*.obj`, `LICENSE`, `CREDITS.md` are kept) | https://github.com/ICT-VGL/ICT-FaceKit | repository about 228 MB; the 158 OBJ files are 405 MB unpacked | MIT, (c) 2020 USC Institute for Creative Technologies. Keep the notice in the app's credits | head shapes, expressions |
| 2 | Human Base Meshes bundle v1.4.1 (`human-base-meshes-bundle-v1.4.1.zip`; the name follows the pattern of v1.2.0 and was not confirmed) | https://www.blender.org/download/demo-files/ | 49 MB | CC0 | hands, feet, body |
| 3 | `100STYLE.zip` (keep only Neutral, HandsInPockets, OnPhoneLeft and OnPhoneRight: walk, idle, turns) | https://zenodo.org/records/8127870 | 1.5 GB | CC BY 4.0. Credit: "The 100STYLE Dataset - Ian Mason" | walk, idle |
| 4 | `mhr-assets-v1-common.zip` and `mhr-assets-v1-lod1.zip` (optional) | https://github.com/facebookresearch/MHR/releases/tag/v1.2.2 | 0.24 + 24.3 MB | Apache 2.0 on the repository. The README does not say separately that the mesh files are covered | body builds and a tested rig |
| 5 | `makehuman_system_assets_cc0.zip` (optional) | https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip | 267 MB | CC0 | tone reference across ages and skin colours, crowd variety |

1 and 2 matter most. 3 replaces the hand-set walk. 4 and 5 can wait.

## What I compared

| Route | What it looks like | Licence, as read | Ship / keep in private git | Verdict |
|---|---|---|---|---|
| MPFB 2 and MakeHuman | Plausible bodies, soft generic faces, dated skins. Not close-up quality | Code GPLv3; base mesh, targets, textures CC0 1.0; output unclaimed. Packs are marked CC0 or CC BY one by one | yes / yes | optional. The add-on itself is not needed |
| MakeHuman skins01 (99 MB), skins02 (72 MB) | Community skins, sizes not stated; several names suggest photographs of real people | CC0 | licence yes, likeness unknown | rejected: whose skin it is cannot be traced |
| Blender Human Base Meshes | Clean sculpting bases, no skin. Realistic and stylised | CC0 | yes / yes | wanted |
| ICT-FaceKit "Light" | Accurate neutral heads and expressions, 26,719 vertices, no textures | MIT (licence file read in full). The "full" model with skin colour is under another USC licence and unreleased | yes / yes, keep the notice | wanted |
| MHR (Meta) | Body, hands and face with 7 levels of detail, no textures | Apache 2.0 | yes / yes, keep the notice | optional |
| Anny (Naver) | MakeHuman shapes with a statistical control | Apache 2.0 and CC0; its `smplx` topology is non-commercial | yes, without that part | adds nothing to 5 |
| Microsoft Rocketbox | 115 rigged people, 417 animations, looks like 2010 | MIT, 4.1 GB repository, archived | yes / yes | weaker than ours |
| SMPL, SMPL-X, MANO, FLAME, AMASS | Research bodies, hands, faces, motion | AMASS terms seen: non-commercial research. The others are widely stated to be the same; not read | no | rejected |
| Ten24 / 3D Scan Store free heads, Eisko | Excellent scans with 8K maps | personal or non-commercial use, as reported by CG Channel and 80.lv | no | rejected. The same shops sell commercial sets |
| Infinite-Realities head (2010) | Very good, the classic test head | CC BY 3.0 | allowed, but it is a named man's face | rejected for likeness |
| ShareTextures human skin | CC0 label, 5 maps | "Custom CC0 ... with specific restrictions", no redistribution | unclear | rejected |
| Hair20K, DiffLocks, LAFAN1 | Hair strands; Ubisoft motion | non-commercial; commercial by request; CC BY-NC-ND 4.0 | no | rejected |
| CMU motion capture | Hundreds of everyday clips, noisy | Second-hand copies quote "may include this data in commercially-sold products"; the official site did not answer | probably | hold until its own page is read |
| Hair card tools (Bystedt, GBH Tool, Cardify and others) | Blender add-ons | free or 15 to 25 USD; licences not all stated | tool only | not needed: `people/` makes its own cards |
| Blender's own hair nodes | Installed with Blender 5.3 | CC0 (licence file read on this Mac) | yes / yes | available now |

No free, clearly licensed, close-up hand scan was found.

## What makes a face convince on a phone

- **Skin.** One pre-integrated lookup (N.L against curvature, Penner 2011), curvature baked in a channel, red scattering widest. Blur only the diffuse: use the detail normal for specular and a softened normal for red and green. Add thickness for light through ears and nostrils. One 128 x 128 texture, no extra pass. Screen-space scattering (Jimenez) looks better and costs a pass; not worth it at night.
- **Specular.** Two lobes, about 0.75 of roughness and 1.3 of roughness, mixed 85 to 15, F0 0.028. Roughness must vary: nose and forehead shiny, cheeks not. Pores belong in the normal and in a cavity term that dims specular.
- **Eyes.** Clear cornea over a sunken iris (or one mesh with a parallax offset), dark limbus blended over 1 mm, sclera never white, a soft shadow under the upper lid, a wet strip along the lower lid. The highlight on the cornea does more than anything else.
- **Mouth and brows.** Teeth darkened toward the back, a real dark gap between lips, brows and lashes as cards with single hairs at the edges.
- **Hair.** Cards with a flow-aligned highlight in two lobes (Karis 2016, Scheuermann 2004), alpha to coverage under 4x MSAA, a dark scalp beneath. No sorting needed.
- **Rain.** Darken and saturate cloth where it is wet, lower roughness on shoulders and head, clump hair into points, lay sparse beads on skin as normals. In this city wetness is what people will be lit by.

Sources: Penner, SIGGRAPH 2011 course; Jimenez et al., Separable Subsurface Scattering (graphics.unizar.es); Karis, Physically based hair shading in Unreal (blog.selfshadow.com, 2016); Scheuermann, Practical real-time hair rendering (SIGGRAPH 2004); Gerard, Fast real-time shading for polygonal hair (arXiv 2302.06468). Eye and mouth notes are from general practice, not from a page I read today.

## What was made, and how it is kept

How to make somebody: [people/guide](people/guide/README.md). The description of each person is one file in `people/cast`.

| In the game | Read by | What is stored |
|---|---|---|
| `packs/people/NAME` | `Engine/Face.*` | the finished head for close views: skin, eyes, mouth, hair and 53 expressions |
| `packs/people/walkers` | `Engine/Jules.*` | whole people for the street. Cloth as 16-bit places in every picture of a loop, read with a smooth curve between four pictures; head, hands and boots on nine bones; hair as strands; four versions for distance, all made from the full one. Cloth, hand and eye pictures are shared |

## Credits and approvals

Approved and used: 1, 2 and 3 of the table above. Not approved and not used: MHR, the MakeHuman packs, MetaHuman, and everything else. The downloads are kept out of git. The FaceKit licence text is in `App/ICT-FaceKit-LICENSE.txt` and ships with the app.

These lines have to appear in the app's credits:

- **ICT-FaceKit**, Copyright (c) 2020 USC Institute for Creative Technologies, used under the MIT licence. The full licence text goes with the credit.
- **The 100STYLE Dataset - Ian Mason**, used under CC BY 4.0 (creativecommons.org/licenses/by/4.0). The movement was changed: blended, slowed, made to loop, arms and hands posed by hand.
- **Human Base Meshes**, Blender Studio, CC0. No credit is required; one is polite.

No face is a real person's. Every head is a blend of many FaceKit identities plus changes of our own, and no measured head is used as it is. All skin, cloth and hair is painted or grown by the scripts in `people/`; there are no photographs of people in it.
