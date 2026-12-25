"""The board at a web address of his own, on a rented Linux server (module board-login): `install.py public <address>` and
`public off`. The password is made here and shown once; the door itself (https, the certificate) is module remote's."""
import sys

import ending
import flowhome  # (install.py put plugin/scripts and plugin/board on the path)
import login
import publicdoor
import signin
import words


def at(args):
    """What install.py returns: 0 done, 1 it did not work, 2 not a command. The board at a web address of his own. If https does not come up, the door is as it was before."""
    if not sys.platform.startswith("linux"):
        print(words.word("这一条是给租来的 Linux 服务器用的。家里的电脑，用看板设置里的「在手机上用」。"))
        return 1
    if flowhome.second():
        print(words.word(publicdoor.SECOND["text"]))
        return 1
    if args == ["off"]:
        publicdoor.close_door()
        login.forget()
        print(signin.put())
        print(words.word("网址关掉了。"))
        return 0
    if len(args) != 1:
        return 2
    domain = args[0].lower().removeprefix("https://").strip("/")
    ending.by_own_steps(129)  # his connection to the server lost halfway: what was begun is put back all the same
    why = publicdoor.open_door(domain, lambda: print(signin.put()))
    if why:
        print(words.word("没有打开。"), words.word(why["key"], **why["vars"]))
        if publicdoor.name():
            print(words.word("原来的网址和密码照旧能用：{url}", url=login.address()))
        return 1
    password = login.new_password()  # only now: until the door is open, the one he has is the one that counts
    print("", words.word("打开：{url}", url=f"https://{domain}/"), words.word("密码：{password}", password=password), "",
          words.word("把密码记下来，它不会再显示。忘了就再运行一次这一行，会给一个新的。"), sep="\n")
    return 0
