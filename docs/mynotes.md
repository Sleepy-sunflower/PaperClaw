开发心得小记
目前的流程基本是：一个 agent 进行 opsx-propose/apply，提交时使用 skill commit-check 进行检查。
另开一个 agent 使用 new-member-review 进行进一步检查。如有问题，告诉第一个 agent 进行修理。
我说实话这可能反而导致整个流程过于冗长，那些文档我自己都看不过来。
是否可以考虑另一种开发方式：先弄出一个能用的系统，再收紧各种安全检查。