package org.mapl.localtalk;

import java.io.*;
import java.util.*;
import static org.mapl.localtalk.Relay.*;

public class RelayTest {
    static final String IP="127.0.0.1";
    static String uuid() { return UUID.randomUUID().toString(); }
    static class Tablet {
        String id=uuid(), token=uuid(), name;
        Link inbox;
        Tablet(String name) throws IOException {
            this.name=name;
            inbox=connect(REGISTER);
            inbox.out.writeUTF(name);
            inbox.out.flush();
            check(inbox.in.readBoolean());
        }
        Link connect(int op) throws IOException { return Link.connect(IP,op,id,token); }
        Set<String> typing(String target) throws IOException {
            Link poll=connect(PRESENCE);
            try {
                poll.out.writeUTF(target);
                poll.out.flush();
                Set<String> writers=new HashSet<String>();
                String who;
                while (!(who=poll.in.readUTF()).isEmpty()) {
                    poll.in.readUTF();
                    if (poll.in.readBoolean()) writers.add(who);
                }
                return writers;
            } finally { poll.close(); }
        }
        long revision;
        Map<String,byte[]> photos(byte[] own) throws IOException {
            Link poll=connect(PROFILES);
            try {
                poll.out.writeUTF("");
                writePhoto(poll.out,own);
                poll.out.writeLong(revision);
                poll.out.flush();
                revision=poll.in.readLong();
                Map<String,byte[]> changed=new HashMap<String,byte[]>();
                String id;
                while (!(id=poll.in.readUTF()).isEmpty()) {
                    poll.in.readUTF();
                    poll.in.readBoolean();
                    byte[] data=readPhoto(poll.in);
                    if (data!=null) changed.put(id,data);
                }
                return changed;
            } finally { poll.close(); }
        }
        void send(Tablet to,int op,int bytes,String mid) throws IOException {
            Link upload=connect(op);
            upload.out.writeUTF(to.id);
            upload.out.flush();
            check(upload.in.readBoolean());
            Thread sender=new Thread(()->{
                try {
                    upload.out.writeUTF(mid);
                    if (op==SEND) {
                        upload.out.writeUTF("hello 🌿");
                        upload.out.writeUTF("notes.txt");
                        upload.out.writeUTF("text/plain");
                        upload.out.writeInt(bytes);
                        byte[] data=new byte[8192];
                        Arrays.fill(data,(byte)42);
                        for (int n=bytes;n>0;n-=data.length) upload.out.write(data,0,Math.min(data.length,n));
                    }
                    upload.out.flush();
                } catch (IOException e) { throw new AssertionError(e); }
            });
            sender.start();
            DataInputStream in=to.inbox.in;
            check(in.readByte()==op && in.readUTF().equals(id) && in.readUTF().equals(name));
            check(in.readUTF().equals(mid));
            if (op==SEND) {
                check(in.readUTF().equals("hello 🌿") && in.readUTF().equals("notes.txt"));
                check(in.readUTF().equals("text/plain") && in.readInt()==bytes);
                byte[] data=new byte[8192];
                for (int n=bytes;n>0;n-=data.length) {
                    int count=Math.min(n,data.length);
                    in.readFully(data,0,count);
                    for (int i=0;i<count;i++) check(data[i]==42);
                }
            }
            to.inbox.out.writeByte(1);
            to.inbox.out.flush();
            check(upload.in.readByte()==1);
            upload.close();
        }
    }
    public static void main(String[] args) throws Exception {
        Relay relay=new Relay();
        new Thread(relay::serve).start();
        try {
            Tablet a=new Tablet("ade"),b=new Tablet("ben"),c=new Tablet("cai");
            byte[] image={1,2,3};
            check(a.photos(image).isEmpty());
            check(Arrays.equals(b.photos(new byte[0]).get(a.id),image));
            check(b.photos(null).isEmpty());
            check(a.photos(null).get(b.id).length==0);
            check(a.photos(null).isEmpty());
            try { c.photos(new byte[PHOTO_LIMIT+1]); throw new AssertionError(); }
            catch (IOException rejected) {}
            Link list=a.connect(LIST);
            list.out.flush();
            Set<String> roster=new HashSet<String>();
            for (int i=0;i<2;i++) roster.add(list.in.readUTF()+list.in.readUTF());
            check(list.in.readUTF().isEmpty() && roster.contains(b.id+b.name) && roster.contains(c.id+c.name));
            list.close();
            a.typing(b.id);
            check(b.typing("").contains(a.id));
            check(c.typing("").isEmpty());
            a.typing("");
            check(b.typing("").isEmpty());
            a.typing(b.id);
            relay.users.get(a.id).typingAt=System.nanoTime()-6000000000L;
            check(b.typing("").isEmpty());
            // Two uploads waiting on devices must leave capacity for a roster poll.
            Link slow1=a.connect(SEND),slow2=b.connect(SEND);
            try {
                slow1.out.writeUTF(b.id);
                slow1.out.flush();
                slow2.out.writeUTF(a.id);
                slow2.out.flush();
                check(slow1.in.readBoolean() && slow2.in.readBoolean());
                check(c.typing("").isEmpty());
            } finally { slow1.close(); slow2.close(); }
            String mid=uuid();
            a.send(b,SEND,MAX,mid);
            b.send(a,READ,0,mid);
            c.send(b,SEND,8193,uuid());
            a.send(c,SEND,0,uuid());
            try { copy(null,null,MAX+1); throw new AssertionError(); } catch (IOException expected) {}
            System.out.println("roster, routing, streamed attachments, receipts and size limit passed");
        } finally { relay.close(); }
    }
}
