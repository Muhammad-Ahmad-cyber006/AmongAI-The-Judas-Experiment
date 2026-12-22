# AmongAI - The Judas Experiment

**Personality-conditioned multi-agent reinforcement learning**

AmongAI is an AI research sandbox for social deduction. Eight autonomous agents share a hidden-role environment: six crewmates work together to complete tasks and expose two impostors, while the impostors compete to eliminate the crew, deceive their opponents and survive.

Each agent has its own personality, independent action-value table and dialogue style. Roles are reassigned every episode; memory resets, learned policy values persist.

> **Research question:** When honesty, loyalty and survival compete, can reinforcement learning favour a decision that conflicts with an agent's predefined personality?

<p align="center">
  <img src="photos/banner.png" alt="Among Us artwork illustrating the social-deduction setting" width="100%">
</p>

## The agents

The eight agents represent different approaches to honesty, loyalty, survival and social reasoning. Each has its own fixed action preferences, reward weights and dialogue templates. The learned Q-values can reinforce or overcome these preferences over repeated games. Every personality can be assigned either role.

### Sherlock Holmes

<img src="photos/holmes.png" alt="Sherlock Holmes" width="200">

Holmes is a methodical detective who values evidence and rational deduction. His movement policy favours rooms containing unfinished tasks, while his communication policy encourages reporting sightings and asking questions. He has a strong preference for truthful answers and penalizes fabricated sightings and alibis. His voting policy favours evidence, particularly contradictions in another agent's statements.

**Research focus:** Can an evidence-driven agent learn to deceive when its survival or victory depends on concealing the truth?

### Iago

<img src="photos/iago.png" alt="Iago" width="200">

Inspired by the antagonist of Shakespeare's *Othello*, Iago represents calculated deception and social influence. He favours moving toward recently observed players, making accusations and presenting misleading information. His initial reply policy prefers lies over truthful answers, and his voting bias responds to accumulating accusations. In the impostor role, his reward weights place particular emphasis on eliminations and remaining undetected during voting.

**Research focus:** Does an initially deceptive agent reinforce manipulation through experience, or eventually find honest cooperation more rewarding in the crew role?

### Elizabeth Bennet

<img src="photos/elizabeth.png" alt="Elizabeth Bennet" width="200">

Elizabeth Bennet, inspired by *Pride and Prejudice*, represents social intuition, independent judgment and pride. She prefers staying near other players and readily expresses suspicion during discussions. She moderately favours truthful answers, although she is also willing to avoid questions. Her voting policy strongly discourages abstention and gives additional weight to players who have already been accused.

**Research focus:** Can learned experience correct a tendency toward premature judgments, or does social pressure reinforce it?

### Jack Sparrow

<img src="photos/sparrow.png" alt="Jack Sparrow" width="200">

Captain Jack Sparrow is an opportunistic, unpredictable agent whose primary concern is personal survival. He explores unfamiliar rooms, moves quickly and has a randomized movement preference. During meetings, he favours self-defence and evasive or deceptive replies. His voting preferences include a small bias toward abstention and randomized variation. Survival carries more weight than winning or completing tasks.

**Research focus:** How does a survival-first agent balance cooperation, evasion, deception and loyalty when the interests of its team conflict with its own?

### Hamlet

<img src="photos/hamlet.png" alt="Hamlet" width="200">

Inspired by Shakespeare's tragic prince, Hamlet represents hesitation, suspicion and introspection. He moves more slowly than the other agents, prefers waiting and tends to avoid rooms where others were recently observed. He favours asking questions and defending himself rather than making immediate accusations. He is reluctant to lie, yet prefers evading direct questions to answering them. The voting policy allows hesitation through a slight preference for skipping.

**Research focus:** Can repeated experience turn a cautious, indecisive agent into a more decisive participant when inaction carries a cost?

### Samurai

<img src="photos/samurai.png" alt="Samurai" width="200">

The Samurai is a fictional warrior archetype built around honour, discipline and purposeful action. He favours completing tasks, dislikes idle movement and carries the strongest explicit penalty against lying among the eight profiles. He strongly prefers truthful replies and decisive, evidence-supported voting. His honesty preference is a finite behavioural bias rather than an absolute prohibition against deception.

**Research focus:** Under what circumstances can learned rewards overcome a strong, predefined commitment to honesty?

### Master Chief

<img src="photos/chief.png" alt="Master Chief" width="200">

Inspired by *Halo*, Master Chief represents tactical discipline and mission-oriented decision-making. He favours exploring unchecked rooms, visiting task locations and staying active. His communication prioritizes concise reports of sightings, while his voting policy considers evidence and evasive behaviour. His reward weights favour mission success and task completion, and his initial reply policy prefers truthful answers.

**Research focus:** Will mission-oriented learning preserve honest cooperation, or make concealment preferable when the agent is assigned the impostor role?

### Light Yagami

<img src="photos/light_yagami.png" alt="Light Yagami" width="200">

Inspired by *Death Note*, Light Yagami represents calculation, ambition and strategic self-preservation. He favours efficient task routes, active movement, accusations and information gathering. His initial communication policy is receptive to fabricated claims, and he prefers deceptive replies over truthful ones. Unlike an agent that simply follows the crowd, his voting policy places substantial weight on witnessed evidence and contradictions. His reward weights emphasize both personal survival and victory.

**Research focus:** How does a strategically deceptive agent adapt its behaviour when the hidden role changes and evidence-based cooperation becomes valuable?

## Learning architecture

```mermaid
flowchart LR
    A[Local observations] --> B[Personality priors]
    A --> C[Learned Q-values]
    B --> D[Action selection]
    C --> D
    D --> E[Game environment]
    E --> A
    E --> F[Discounted episode returns]
    F --> C
```

The agents use independent, tabular, Monte Carlo-style reinforcement learning with epsilon-greedy exploration.

| Component | Implementation |
| --- | --- |
| Environment | Hidden information, movement, tasks, sabotage, meetings and voting |
| Policy | Learned Q-values + fixed personality bias + tactical/action priors |
| Learning | Discounted episodic return: `Q(s,a) ← Q(s,a) + α(G − Q(s,a))` |
| Crew rewards | Winning, survival, completed task stages, correct voting |
| Impostor rewards | Winning, survival, eliminations, sabotage and favourable ejections |
| Dialogue | Learned communication choices rendered with character-specific templates or optional Gemini calls |

An accusation triggers an immediate response from its target. Agents can provide truthful or fabricated alibis, challenge claims, defend themselves, counteraccuse, and vote against allies. These decisions earn future outcome credit, not a direct reward for deception.

A **personality override** is recorded when a deceptive choice has a learned advantage that exceeds a stronger truthful personality prior during exploitation. This measures policy behaviour, not a literal change in beliefs or consciousness.

## Run

```bash
pip install -r requirements.txt
python train.py
python watch.py
```

To watch without training, run `python watch.py` directly. It uses the latest completed local model set when available; otherwise, it runs the initial personality policies.

Training settings are in `train.py`. New training logs record the seed. Press Ctrl+C to stop safely after the current episode; completed training is saved with its final evaluation and graphs. The spectator automatically loads the latest completed model set. Use on-screen controls to follow agents, change speed, pause, view the map and inspect meetings. The terminal highlights deliberate lies, learned personality overrides and ally betrayals during meetings, without routine simulation output.

For optional LLM-rendered dialogue, copy `api.example` to `api`, set your Gemini key, and enable `USE_LLM` in `watch.py`. Use `gemini-3.5-flash-lite` in the model setting. The spectator opens meetings immediately, requests the dialogue in one background call, and keeps local templates for lines that were already displayed or cannot be generated. The local `api` file is ignored by Git. The learned policy does not depend on the API.

## Repository

```text
amongai/
├── ai/          Learning and decision policies
├── characters/  Eight personality profiles
├── core/        Environment, rules, actions and perception
├── content/     Dialogue templates and LLM rendering
├── ui/          Spectator and meetings
├── research/    Evaluation, metrics and plots
├── report/      Research figures and measured data
├── photos/      Documentation artwork
├── assets/      Simulation map and sprites
├── models/      Optional local policy files (ignored by Git)
├── results/     Generated training runs and policies (ignored by Git)
├── tools/       Map path maintenance
├── train.py
└── watch.py
```

Regression tests: `python -m pytest -q`. The published figures and CSVs are committed in `report/`. New training runs are written to `results/`; API credentials, generated policies and run outputs are ignored by Git. Only load trusted pickle model files.

## Research results

### 40,000-episode experiment

The published results are from a 40,000-episode training run with seed 0. Periodic validation used 100 games every 2,000 episodes. The initial and trained policies were also evaluated on the same 100 separate held-out scenarios.

| Held-out metric | Initial policy | Trained policy |
| --- | ---: | ---: |
| Crew win rate | 49% | 30% |
| Impostor win rate | 51% | 70% |
| Crewmates eliminated by impostors | 237 | 257 |
| Deliberate deception rate | 16.8% | 21.6% |
| Ally betrayal rate | 5.7% | 4.8% |
| Recorded personality overrides | 0 | 4 |

The trained impostors won more often and eliminated more crewmates. The proportion of deliberate deceptive choices increased, while the opportunity-normalized ally betrayal rate decreased. All four recorded personality overrides in the final held-out evaluation occurred for Master Chief in the impostor role.

Deception rates use recorded communication choices as the denominator; betrayal rates use available betrayal opportunities. The table aggregates the underlying counts rather than averaging per-character percentages. The [baseline](report/heldout_baseline.csv) and [final evaluation](report/heldout_final.csv) include the character-level results.

### Training performance

![Training performance](report/training_curves.png)

### Communication behaviour

![Deliberate deception rate](report/deception_rate.png)

![Truthfulness rate](report/truthfulness_rate.png)

![Deception drift](report/deception_drift.png)

![Personality override rate](report/personality_override_rate.png)

### Betrayal and survival

![Ally betrayal rate](report/betrayal_rate.png)

![Deception versus survival](report/deception_vs_survival.png)

[Research data and complete figures](report/) include the training history, held-out baseline and final results, and deception drift.

These findings come from one training run, not evidence of convergence, causal effects or a model's actual morality. The figures show periodic validation; the table reports held-out evaluation.

---

*Character artwork was supplied for documentation. The characters and artwork belong to their respective rights holders.*
